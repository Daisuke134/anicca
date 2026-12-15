import csv,hashlib,json,math,pathlib,platform
import numpy as np
from scipy.special import betainc,ndtr,logsumexp
from scipy.optimize import minimize
from itertools import product
P=pathlib.Path(__file__).parent
SOURCE='72cd93293196be0b7a99ddd095de97aab72f7dfb6441d30763963d5980b0c556'
def require(ok,msg):
    if not ok: raise ValueError(msg)
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
require(sha(P/'data.csv')==SOURCE,'source hash')
# Only happy slider and presence flags; no other item values read or retained.
people={}; patterns={}; rows=0
with (P/'data.csv').open() as f:
    for r in csv.DictReader(f):
        rows+=1
        i=r['id']; w=int(r['wave'])-1; k=r['item']
        require(0<=w<98,'wave')
        key=(i,w); p=patterns.setdefault(key,set()); require(k not in p,'duplicate'); p.add(k)
        a=people.setdefault(i,np.full(98,101,dtype=int))
        if k=='happy':
            v=float(r['resp']); require(v.is_integer() and 0<=v<=100,'rating')
            a[w]=int(v)
require(rows==43510 and len(people)==100 and len(patterns)==8702,'source size')
require(all(p=={'happy','relaxed','sad','angry','stressed'} for p in patterns.values()),'partial prompt')
ids=sorted(people)
train=[i for i in ids if hashlib.sha256(('bounded-ema-1216:'+i).encode()).digest()[0]<180]
test=[i for i in ids if i not in train]
require(not set(train)&set(test) and len(test)>15,'split')
X=np.stack([people[i] for i in train]); N,D=X.shape; K=102
def norm(a): return a/a.sum(axis=-1,keepdims=True)
def counts(y): return np.bincount(y.ravel(),minlength=K).astype(float)
base=norm(counts(X)+.5)
edges=np.arange(.5,100,1)/100
def beta_interior(z):
    a,b=np.exp(z)
    c=np.diff(betainc(a,b,edges))
    return norm(np.maximum(c,1e-14))
def beta_fit(c):
    def obj(z): return -c[1:100]@np.log(beta_interior(z))
    r=minimize(obj,np.log([2.,2.]),bounds=[(-3,5),(-3,5)],method='L-BFGS-B')
    require(r.success,'beta optimizer')
    return r.x
def zoib(c):
    c=c+.01
    q=norm(np.array([c[0],c[1:100].sum(),c[100],c[101]]))
    z=beta_fit(c)
    return np.r_[q[0],q[1]*beta_interior(z),q[2:]],z
prior,bz=zoib(counts(X))
def gauss(c,clip):
    m=c[101]/c.sum(); y=np.arange(101)/100; w=norm(c[:101])
    mu=w@y; sd=max(.015,np.sqrt(w@(y-mu)**2))
    cut=(np.arange(102)-.5)/100
    cdf=ndtr((cut-mu)/sd); mass=np.diff(cdf)
    outside=cdf[0]+1-cdf[-1]
    if clip: mass[0]+=cdf[0];mass[-1]+=1-cdf[-1]
    # Extra invalid category 102 (zero for clipped).
    p=np.r_[(1-m)*mass,m,0 if clip else (1-m)*outside]
    return p,(1-m)*outside
# Shared 3-state HMM, learned on complete scheduled sequences incl missing category 101.
S=3; pi=np.ones(S)/S; A=np.full((S,S),.1);np.fill_diagonal(A,.8)
E=np.stack([norm(base*np.r_[np.exp(-((np.arange(101)/100-u)/.25)**2),1]+.0001) for u in [.15,.5,.85]])
def fb(x,pi,A,E):
    a=np.zeros((len(x),x.shape[1],S)); b=np.ones_like(a); scale=np.zeros(x.shape)
    a[:,0]=pi*E[:,x[:,0]].T; scale[:,0]=a[:,0].sum(1);a[:,0]/=scale[:,0,None]
    for t in range(1,x.shape[1]):
        a[:,t]=(a[:,t-1]@A)*E[:,x[:,t]].T;scale[:,t]=a[:,t].sum(1);a[:,t]/=scale[:,t,None]
    for t in range(x.shape[1]-2,-1,-1):
        b[:,t]=(b[:,t+1]*E[:,x[:,t+1]].T)@A.T/scale[:,t+1,None]
    g=norm(a*b)
    q=np.zeros_like(A)
    for t in range(x.shape[1]-1):
        xi=a[:,t,:,None]*A[None,:,:]*(b[:,t+1]*E[:,x[:,t+1]].T)[:,None,:]
        q+=(xi/xi.sum((1,2),keepdims=True)).sum(0)
    return g,q,float(np.log(scale).sum())
ll=[]
for it in range(40):
    g,q,l=fb(X,pi,A,E);ll.append(l)
    pi=norm(g[:,0].sum(0)+.5); A=norm(q+.5)
    E=norm(np.stack([np.bincount(X.ravel(),weights=g[:,:,j].ravel(),minlength=K) for j in range(S)])+.5)
ll.append(fb(X,pi,A,E)[2])
params={'source':SOURCE,'base':base.tolist(),'zoib':prior.tolist(),'beta_logshape':bz.tolist(),'pi':pi.tolist(),'transition':A.tolist(),'emission':E.tolist(),'counts':counts(X).tolist(),'blend':.5,'shrinkage':30,'cut':49,'iterations':40}
pp=P/'params.json';pp.write_text(json.dumps(params,sort_keys=True,indent=2)+'\n')
p=json.loads(pp.read_text()); pi=np.array(p['pi']); A=np.array(p['transition']); E=np.array(p['emission']);prior=np.array(p['zoib']);base=np.array(p['base']); tc=np.array(p['counts'])
def own(y):
    c=counts(y)+30*prior
    return zoib(c)[0],norm(counts(y)+30*base),c
def hmm(s,pm,blend=.5):
    e=(1-blend)*E+blend*pm
    a=pi.copy()
    for j,v in enumerate(s):
        if j:a=a@A
        a=norm(a*e[:,v])
    return a@A,e
def open_pred(a,e,n):
    out=[]
    for _ in range(n):out.append(a@e);a=a@A
    return np.asarray(out)
def seqscore(a,e,y):
    # Forward chain rule of fixed joint distribution; not a rolling forecasting score.
    loga=np.log(a); logA=np.log(A); score=0.
    for v in y:
        z=loga+np.log(e[:,v]); l=logsumexp(z);score-=l
        loga=logsumexp((z-l)[:,None]+logA,axis=0)
    return score/len(y)
def seqind(a,e,y):
    score=0.
    for v in y:
        b=a*e[:,v];score-=np.log(b.sum());a=norm(b)@A
    return score/len(y)
scores={}; outmass={}; audits=[]; endpoints={}
def metrics(pm,y,joint):
    require(np.all(pm>=0) and np.max(abs(pm.sum(1)-1))<1e-10,'normalization')
    ix=np.arange(len(y)); prob=pm[ix,y]
    require(np.all(prob>0),'zero true probability')
    r=y!=101
    observed=pm[:,:101].sum(1)
    if pm.shape[1]>102: observed+=pm[:,102] # latent out-of-range still observed
    rprob=np.where(r,observed,pm[:,101])
    # MAE uses conditional expected clipped rating for all models (invalid not a rating).
    v=pm[:,:101]; vnorm=v/v.sum(1,keepdims=True)
    means=vnorm@(np.arange(101)/100)
    cdf=np.cumsum(vnorm,axis=1)
    lo=(cdf<.05).sum(1);hi=(cdf<.95).sum(1)
    return [float(-np.log(prob).mean()),float(joint),float(-np.log(prob[r]/observed[r]).mean()),float(-np.log(rprob).mean()),float(((observed-r)**2).mean()),float(abs(means[r]-y[r]/100).mean()),float(((y[r]>=lo[r])&(y[r]<=hi[r])).mean()),float(pm[:,101].mean())]
for j,i in enumerate(test):
    x=people[i]; s=x[:49]; y=x[49:]
    ds=people[test[(j+1)%len(test)]][:49]
    require((s!=101).sum()>0 and (y!=101).sum()>0,'empty observed')
    z,c,cnt=own(s); dz,dc,_=own(ds)
    gaussian,om=gauss(cnt,False); clipped,_=gauss(cnt,True)
    gpop,_=gauss(tc+.5,True)
    allp={'population_zoib':prior,'population_clipped_gaussian':gpop,'own_gaussian':gaussian,'own_clipped_gaussian':clipped,'own_zoib':z,'own_categorical':c,'donor_zoib':dz}
    for k,pm in allp.items():
        pred=np.tile(pm,(49,1)); jj=-np.log(pred[np.arange(49),y]).mean()
        scores.setdefault(k,[]).append(metrics(pred,y,jj))
        outmass.setdefault(k,[]).append(float(pm[102] if len(pm)>102 else 0))
    for k,h,pers,blend in [('own_hmm',s,c,.5),('donor_hmm',ds,dc,.5),('state_only_hmm',s,c,0)]:
        a,e=hmm(h,pers,blend);pred=open_pred(a,e,49);jj=seqscore(a,e,y)
        audits.append(abs(jj-seqind(a,e,y)))
        # brute-force three-step likelihood
        total=sum(a[seq[0]]*e[seq[0],y[0]]*A[seq[0],seq[1]]*e[seq[1],y[1]]*A[seq[1],seq[2]]*e[seq[2],y[2]] for seq in product(range(S),repeat=3))
        audits.append(abs(-np.log(total)/3-seqscore(a,e,y[:3])))
        require(np.array_equal(pred,open_pred(a,e,49)),'open loop repeat')
        scores.setdefault(k,[]).append(metrics(pred,y,jj));outmass.setdefault(k,[]).append(0.)
require(max(audits)<1e-10,'independent likelihood')
rng=np.random.default_rng(1216); idx=rng.integers(0,len(test),(4000,len(test)))
contr={}
for a,b in [('own_zoib','own_gaussian'),('own_zoib','own_clipped_gaussian'),('own_zoib','population_zoib'),('own_zoib','donor_zoib'),('own_hmm','own_categorical'),('own_hmm','own_zoib'),('own_hmm','donor_hmm'),('own_hmm','state_only_hmm')]:
    d=np.array(scores[a])-np.array(scores[b]);contr[a+'-'+b]={'delta':d.mean(0).tolist(),'ci':np.quantile(d[idx].mean(1),[.025,.975],axis=0).T.tolist()}
T=np.stack([people[i] for i in test])
receipt={'status':'PARTIAL_NEW_STUDY_HELD_PERSON_OPEN_LOOP_NO_PROMOTION','source_sha256':SOURCE,'params_sha256':sha(pp),'code_sha256':sha(pathlib.Path(__file__)),'train_persons':len(train),'test_persons':len(test),'train_slots':int(X.size),'train_missing':int((X==101).sum()),'support_slots':int(T[:,:49].size),'query_slots':int(T[:,49:].size),'query_missing':int((T[:,49:]==101).sum()),'query_zero':int((T[:,49:]==0).sum()),'query_hundred':int((T[:,49:]==100).sum()),'metrics_order':['marginal_joint_category_nll','trajectory_joint_nll_per_slot','observed_rating_nll','response_indicator_nll','response_brier','observed_mae','observed_90pct_coverage','predicted_missing_rate'],'metrics':{k:np.mean(v,0).tolist() for k,v in scores.items()},'invalid_mass':{k:float(np.mean(v)) for k,v in outmass.items()},'contrasts':contr,'hmm_train_ll_initial_final':[ll[0],ll[-1]],'hmm_em_updates':40,'hmm_min_ll_delta':float(np.min(np.diff(ll))),'max_independent_joint_error':float(max(audits)),'prior_beta_shape':np.exp(bz).tolist(),'prior_endpoint_missing_probs':prior[[0,100,101]].tolist(),'python':platform.python_version(),'numpy':np.__version__,'scipy':__import__('scipy').__version__}
(P/'receipt.json').write_text(json.dumps(receipt,sort_keys=True,indent=2)+'\n')
print(json.dumps({k:v for k,v in receipt.items() if k!='contrasts'},sort_keys=True))
print(json.dumps({k:[v['delta'][1],v['ci'][1]] for k,v in contr.items()}))
