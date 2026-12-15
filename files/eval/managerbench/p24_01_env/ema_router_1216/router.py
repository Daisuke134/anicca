import csv,hashlib,json,pathlib,platform
import numpy as np
from scipy.special import expit,logsumexp
from scipy.optimize import minimize
P=pathlib.Path(__file__).parent
def req(x,m):
    if not x: raise ValueError(m)
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def norm(a): return a/a.sum(axis=-1,keepdims=True)
SOURCE='72cd93293196be0b7a99ddd095de97aab72f7dfb6441d30763963d5980b0c556'
req(sha(P/'data.csv')==SOURCE,'source')
people={}; excluded=set(); seen=set()
with (P/'data.csv').open() as f:
    for r in csv.DictReader(f):
        i=r['id']
        if hashlib.sha256(('bounded-ema-1216:'+i).encode()).digest()[0]>=180:
            excluded.add(i); continue
        if r['item']!='happy': continue
        w=int(r['wave'])-1; v=float(r['resp'])
        req(0<=w<98 and v.is_integer() and 0<=v<=100 and (i,w) not in seen,'row')
        seen.add((i,w)); people.setdefault(i,np.full(98,101,dtype=int))[w]=int(v)
ids=sorted(people,key=lambda i:hashlib.sha256(('router-dev-1216:'+i).encode()).digest())
req(len(ids)==74 and len(excluded)==26,'prior split')
fit,cal,dev=ids[:44],ids[44:59],ids[59:]
req(len(set(fit+cal+dev))==74,'split')
X=np.stack([people[i] for i in fit]); S=3; K=102
def counts(y):return np.bincount(y.ravel(),minlength=K).astype(float)
base=norm(counts(X)+.5)
pi=np.ones(S)/S; A=np.full((S,S),.1);np.fill_diagonal(A,.8)
E=np.stack([norm(base*np.r_[np.exp(-((np.arange(101)/100-u)/.25)**2),1]+.0001) for u in [.15,.5,.85]])
# Reuse the pinned prior implementation of forward-backward.
src=(P/'original.py').read_text()
exec(src[src.index('def fb('):src.index('ll=[]')])
ll=[]
for _ in range(40):
    g,q,l=fb(X,pi,A,E);ll.append(l)
    pi=norm(g[:,0].sum(0)+.5); A=norm(q+.5)
    E=norm(np.stack([np.bincount(X.ravel(),weights=g[:,:,j].ravel(),minlength=K) for j in range(S)])+.5)
ll.append(fb(X,pi,A,E)[2])
def expert(s,y,blend):
    own=norm(counts(s)+30*base)
    e=(1-blend)*E+blend*own
    a=pi.copy()
    for v in s: a=norm(a*e[:,v])@A
    b=a.copy(); out=[]; score=0.
    for v in y:
        out.append(a@e);a=a@A
        z=b*e[:,v];score+=np.log(z.sum());b=norm(z)@A
    # independent log-domain forward
    la=np.log(b if False else start(s,e)); logA=np.log(A); chk=0.
    for v in y:
        z=la+np.log(e[:,v]);l=logsumexp(z);chk+=l
        la=logsumexp((z-l)[:,None]+logA,axis=0)
    req(abs(score-chk)<1e-9,'joint independent')
    return score,np.array(out)
def start(s,e):
    a=pi.copy()
    for v in s:a=norm(a*e[:,v])@A
    return a
def pair(s,y):
    own=norm(counts(s)+30*base)
    f=np.array([1.,4*((s==101).mean()-.1),4*(abs(own-base).sum()/2-.3)])
    l0,p0=expert(s,y,0);l1,p1=expert(s,y,.5)
    return f,np.array([l0,l1]),np.stack([p0,p1]),own
def mixlog(l,w):return np.logaddexp(l[0]+np.log1p(-w),l[1]+np.log(w))
C=[pair(people[i][:49],people[i][49:]) for i in cal]
def objective(b,constant=False):
    result=0.
    for f,l,_,_ in C:
        w=np.clip(expit(b[0] if constant else f@b),1e-9,1-1e-9)
        result-=mixlog(l,w)
    return result+(0 if constant else .5*(b[1:]@b[1:]))
fitw=minimize(lambda b:objective(b,True),[0.],method='L-BFGS-B',bounds=[(-8,8)])
router=minimize(objective,[0.,0.,0.],method='L-BFGS-B',bounds=[(-8,8)]*3)
req(fitw.success and router.success,'router optimizer')
params={'pi':pi.tolist(),'A':A.tolist(),'E':E.tolist(),'base':base.tolist(),'constant':fitw.x.tolist(),'router':router.x.tolist(),'source':SOURCE,'prior_code_sha':sha(P/'original.py')}
pp=P/'params.json';pp.write_text(json.dumps(params,sort_keys=True,indent=2)+'\n')
z=json.loads(pp.read_text());pi=np.array(z['pi']);A=np.array(z['A']);E=np.array(z['E']);base=np.array(z['base']);b=np.array(z['router'])
def weight(f):return float(np.clip(expit(f@b),1e-9,1-1e-9))
def metrics(p,y,l):
    req(np.all(p>=0) and np.allclose(p.sum(1),1),'PMF')
    q=p[np.arange(len(y)),y];obs=y!=101;v=p[:,:101];v=norm(v)
    return [-l/len(y),float(-np.log(q).mean()),float(((p[:,101]-(~obs))**2).mean()),float(abs(v[obs]@(np.arange(101)/100)-y[obs]/100).mean())]
results={};weights=[]
for j,i in enumerate(dev):
    s,y=people[i][:49],people[i][49:]
    f,l,p,own=pair(s,y);w=weight(f);weights.append(w)
    f2,l2,p2,_=pair(people[dev[(j+1)%len(dev)]][:49],y)
    # Query alteration must not change features or open-loop PMFs.
    ff,_,pq,_=pair(s,y[::-1]);req(np.array_equal(f,ff) and np.array_equal(p,pq),'future leakage')
    q=np.tile(own,(49,1)); prior=np.tile(base,(49,1))
    d={'state_only':(p[0],l[0]),'own_hmm':(p[1],l[1]),'own_categorical':(q,np.log(q[np.arange(49),y]).sum()),'population':(prior,np.log(prior[np.arange(49),y]).sum())}
    for name,ww in [('equal_mix',.5),('constant_mix',float(expit(z['constant'][0]))),('router',w)]:
        d[name]=((1-ww)*p[0]+ww*p[1],mixlog(l,ww))
    ww=weight(f2);d['donor_router']=((1-ww)*p2[0]+ww*p2[1],mixlog(l2,ww))
    for k,(pm,jl) in d.items():results.setdefault(k,[]).append(metrics(pm,y,jl))
idx=np.random.default_rng(1216).integers(0,15,(4000,15))
contr={}
for k in results:
    if k=='router':continue
    delta=np.array(results['router'])-np.array(results[k])
    contr[k]={'joint_delta':float(delta[:,0].mean()),'ci':np.quantile(delta[idx,0].mean(1),[.025,.975]).tolist()}
r={'status':'PARTIAL_TRAIN_ONLY_DEVELOPMENT_NO_PROMOTION','source_sha':SOURCE,'code_sha':sha(P/'router.py'),'params_sha':sha(pp),'prior_excluded':len(excluded),'split':[44,15,15],'query_slots':735,'hmm_ll':[ll[0],ll[-1]],'router_coefficients':b.tolist(),'constant_weight':float(expit(z['constant'][0])),'dev_weight_range':[min(weights),max(weights)],'metrics_order':['joint_nll','marginal_nll','missing_brier','observed_mae'],'metrics':{k:np.mean(v,axis=0).tolist() for k,v in results.items()},'contrasts_router_minus':contr,'future_checks':15,'python':platform.python_version(),'numpy':np.__version__,'scipy':__import__('scipy').__version__}
(P/'receipt.json').write_text(json.dumps(r,sort_keys=True,indent=2)+'\n');print(json.dumps(r))
