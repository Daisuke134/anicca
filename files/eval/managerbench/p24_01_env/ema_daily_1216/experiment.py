import csv, hashlib, json, math, sys, pathlib, platform
import numpy as np
from scipy.optimize import minimize
from scipy.linalg import cho_factor, cho_solve
ROOT=pathlib.Path(__file__).parent
raw=ROOT/'westhoff.csv'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def require(ok,msg):
    if not ok: raise ValueError(msg)
require(sha(raw)=='cfa2ce117bdad1e14ea7671b728ad8aa76ebbb45f2c665f389d03d7b8309412f','source hash')
# Only parse the specified columns and never persist respondent-level results.
people={}; seen=set(); rows=0; selected=0
with raw.open() as f:
    for r in csv.DictReader(f):
        rows+=1
        if r['item']!='PBAT-1': continue
        selected+=1
        i=r['id']; w=int(r['wave']); y=float(r['resp'])
        require(1<=w<=105 and 0<=y<=100 and (i,w) not in seen,'invalid response or duplicate')
        seen.add((i,w))
        people.setdefault(i,{}).setdefault((w-1)//5,[]).append(y/100)
def pack(i):
    t=np.array(sorted(people[i])); y=np.array([np.mean(people[i][d]) for d in t])
    return t,y
ids=sorted(people)
train=[i for i in ids if hashlib.sha256(('ema-1216:'+i).encode()).digest()[0]<180]
test=[i for i in ids if i not in train]
require(not set(train)&set(test),'split')
tr=[pack(i) for i in train]
mu=np.array([np.mean([y[t==d][0] for t,y in tr if d in t]) for d in range(21)])
require(np.isfinite(mu).all(),'mean')
tr=[(t,y-mu[t]) for t,y in tr]
def K(t,s,v,tau,diag=False):
    a,b,c=v
    out=a+ (b*np.exp(-np.abs(t[:,None]-s[None,:])/tau) if b else np.zeros((len(t),len(s))))
    if diag: out=out+np.eye(len(t))*c
    return out
def nll(y,c):
    cf=cho_factor(c,lower=True,check_finite=True)
    return .5*(len(y)*math.log(2*math.pi)+2*np.log(np.diag(cf[0])).sum()+y@cho_solve(cf,y))
def fit(tau):
    def obj(logv):
        z=np.exp(logv); v=[z[0],z[1],z[2]] if tau else [z[0],0,z[1]]
        return sum(nll(y,K(t,t,v,tau or 1,True)) for t,y in tr)
    res=[]
    for s in [[.03,.02,.01],[.01,.04,.02],[.04,.005,.03]]:
        a=s if tau else [s[0],s[2]]
        rr=minimize(obj,np.log(a),method='L-BFGS-B',bounds=[(-14,0)]*len(a))
        res.append(rr)
    require(all(r.success for r in res),'optimizer')
    rr=min(res,key=lambda r:r.fun); z=np.exp(rr.x)
    v=z.tolist() if tau else [float(z[0]),0,float(z[1])]
    return {'v':v,'tau':tau or 1,'objective':float(rr.fun),'converged':len(res)}
static=fit(None)
grid=[fit(tau) for tau in [.25,1,3,7,14,30,90]]
dynamic=min(grid,key=lambda x:x['objective'])
# Last residual baseline: only train persons calibrate residual prediction errors.
errors=[]
for t,y in tr:
    s=t<14; q=t>=14
    if s.sum()>=4 and q.sum()>=2: errors.extend(y[q]-y[s][-1])
lastvar=float(np.mean(np.square(errors)))
params={'mu':mu.tolist(),'static':static,'dynamic':dynamic,'lastvar':lastvar}
pp=ROOT/'params.json';pp.write_text(json.dumps(params,sort_keys=True,indent=2)+'\n')
require(json.loads(pp.read_text())==params,'reload')
def predict(t,y,q,p):
    v=p['v']; tau=p['tau']
    cross=K(q,t,v,tau); cf=cho_factor(K(t,t,v,tau,True),lower=True)
    return mu[q]+cross@cho_solve(cf,y-mu[t]), K(q,q,v,tau,True)-cross@cho_solve(cf,cross.T)
held=[]
for i in test:
    t,y=pack(i); s=t<14; q=t>=14
    if s.sum()>=4 and q.sum()>=2: held.append((t[s],y[s],t[q],y[q]))
require(len(held)>10,'too few held')
scores={k:[] for k in ['population','static','dynamic','last','static_donor','dynamic_donor']}
maxaudit=0.; maxcausal=0.; outside={k:[] for k in scores}
from scipy.special import ndtr
for j,(s,y,q,z) in enumerate(held):
    ds,dy,_,_=held[(j+1)%len(held)]
    preds={'population':(mu[q],K(q,q,static['v'],1,True)),
           'static':predict(s,y,q,static),'dynamic':predict(s,y,q,dynamic),
           'last':(mu[q]+y[-1]-mu[s[-1]],np.eye(len(q))*lastvar),
           'static_donor':predict(ds,dy,q,static),'dynamic_donor':predict(ds,dy,q,dynamic)}
    for k,(m,c) in preds.items():
        sd=np.sqrt(np.diag(c)); delta=z-m
        joint=nll(delta,c)/len(q)
        e,w=np.linalg.eigh(c)
        audit=.5*(len(q)*math.log(2*math.pi)+np.log(e).sum()+np.sum((w.T@delta)**2/e))/len(q)
        maxaudit=max(maxaudit,abs(joint-audit))
        marg=.5*np.mean(np.log(2*math.pi*sd**2)+(delta/sd)**2)
        scores[k].append([float(marg),float(joint),float(np.abs(delta).mean()),float((np.abs(delta)<=1.644853626951*sd).mean())])
        outside[k].append(float(np.mean(ndtr(-m/sd)+ndtr((m-1)/sd))))
    # Query subset cannot change individual open-loop predictive marginals.
    m,c=preds['dynamic']
    for n,d in enumerate(q):
        mm,cc=predict(s,y,np.array([d]),dynamic)
        maxcausal=max(maxcausal,abs(mm[0]-m[n]),abs(cc[0,0]-c[n,n]))
require(maxaudit<1e-9 and maxcausal<1e-9,'audit')
rng=np.random.default_rng(1216); idx=rng.integers(0,len(held),(4000,len(held)))
contrasts={}
for a,b in [('dynamic','static'),('dynamic','population'),('dynamic','last'),('dynamic','dynamic_donor'),('static','static_donor')]:
    delta=np.array(scores[a])-np.array(scores[b])
    boot=delta[idx].mean(axis=1)
    contrasts[a+'-'+b]={'mean':delta.mean(axis=0).tolist(),'ci':np.quantile(boot,[.025,.975],axis=0).T.tolist()}
result={'status':'PARTIAL_HELD_PERSON_DAILY_OPEN_LOOP_NO_PROMOTION','source_sha256':sha(raw),'code_sha256':sha(pathlib.Path(__file__)),'params_sha256':sha(pp),'rows':rows,'selected_item_rows':selected,'persons':len(ids),'train_persons':len(train),'test_assigned':len(test),'test_eligible':len(held),'support_days':sum(len(x[0]) for x in held),'query_days':sum(len(x[2]) for x in held),'train_days':sum(len(t) for t,y in tr),'grid':grid,'static':static,'dynamic':dynamic,'metrics_order':['marginal_nll','joint_nll_per_day','mae_0_1','coverage90'],'metrics':{k:np.mean(v,axis=0).tolist() for k,v in scores.items()},'outside_probability':{k:float(np.mean(v)) for k,v in outside.items()},'contrasts':contrasts,'max_independent_nll_error':maxaudit,'max_query_subset_error':maxcausal,'python':platform.python_version(),'numpy':np.__version__,'scipy':__import__('scipy').__version__}
(ROOT/'receipt.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
print(json.dumps(result,sort_keys=True))
