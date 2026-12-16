import csv, hashlib, json, pathlib, platform
import numpy as np
from scipy.special import expit, logsumexp
P=pathlib.Path(__file__).parent
def req(x,m):
    if not x: raise ValueError(m)
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def norm(x): return x/x.sum(axis=-1,keepdims=True)
req(sha(P/'params.json')=='8fb799c6156137bd1d383ca3ffaa5d5674faa3e7342f2b0b9ae6c968c400b5d4','checkpoint')
req(sha(P/'target.csv')=='1b769544011e85a4b298f29e94b624b0fa50595eaecc703972516636df497743','source')
z=json.loads((P/'params.json').read_text())
pi,A,E,base=[np.array(z[k]) for k in ['pi','A','E','base']]
mapping=np.zeros((102,6));mapping[np.arange(101),np.arange(101)*5//101]=1;mapping[101,5]=1
E=E@mapping;base=base@mapping
people={};seen=set();rows=0;items=set()
with (P/'target.csv').open() as f:
    for r in csv.DictReader(f):
        rows+=1;items.add(r['item'])
        if r['item']!='happy': continue
        i=r['id'];w=int(r['wave'])-1;v=float(r['resp'])
        req(0<=w<84 and v.is_integer() and 1<=v<=5 and (i,w) not in seen,'row')
        seen.add((i,w));people.setdefault(i,np.full(84,5,dtype=int))[w]=int(v)-1
req(len(people)==166 and len(seen)==11176 and rows==78232,'scope')
ids=sorted(people,key=lambda i:hashlib.sha256(i.encode()).digest())
def expert(s,y,blend,own):
    e=(1-blend)*E+blend*own
    a=pi.copy()
    for v in s:a=norm(a*e[:,v])@A
    b=a.copy();la=np.log(a);score=0.;chk=0.;out=[]
    for v in y:
        out.append(a@e);a=a@A
        q=b*e[:,v];score+=np.log(q.sum());b=norm(q)@A
        q2=la+np.log(e[:,v]);l=logsumexp(q2);chk+=l
        la=logsumexp((q2-l)[:,None]+np.log(A),axis=0)
    req(abs(score-chk)<1e-9,'joint independent')
    return score,np.array(out)
def pair(s,y):
    own=norm(np.bincount(s,minlength=6)+30*base)
    f=np.array([1.,4*((s==5).mean()-.1),4*(abs(own-base).sum()/2-.3)])
    l0,p0=expert(s,y,0,own);l1,p1=expert(s,y,.5,own)
    return f,np.array([l0,l1]),np.stack([p0,p1]),own
def mixture(p,l,w):return (1-w)*p[0]+w*p[1],np.logaddexp(l[0]+np.log1p(-w),l[1]+np.log(w))
def metrics(p,y,l):
    req(np.all(p>=0) and np.allclose(p.sum(1),1),'pmf')
    obs=y!=5;v=norm(p[:,:5]);cdf=v.cumsum(1)
    lo=(cdf<.05).sum(1);hi=(cdf<.95).sum(1)
    return [-l/len(y),float(-np.log(p[np.arange(len(y)),y]).mean()),float(((p[:,5]-(~obs))**2).mean()),float(abs(v[obs]@np.arange(1,6)-(y[obs]+1)).mean()) if obs.any() else None,int(((y>=lo)&(y<=hi)&obs).sum()),int((hi[obs]-lo[obs]).sum()),int(obs.sum())]
results={};weights=[]
for j,i in enumerate(ids):
    s,y=people[i][:42],people[i][42:]
    f,l,p,own=pair(s,y);w=float(expit(f@np.array(z['router'])));weights.append(w)
    ff,_,pq,_=pair(s,y[::-1]);req(np.array_equal(f,ff) and np.array_equal(p,pq),'leakage')
    f2,l2,p2,_=pair(people[ids[(j+1)%len(ids)]][:42],y)
    q=np.tile(own,(42,1));prior=np.tile(base,(42,1))
    d={'state_only':(p[0],l[0]),'own_hmm':(p[1],l[1]),'own_categorical':(q,np.log(q[np.arange(42),y]).sum()),'population':(prior,np.log(prior[np.arange(42),y]).sum())}
    for name,ww in [('equal_mix',.5),('constant_mix',float(expit(z['constant'][0]))),('router',w)]:d[name]=mixture(p,l,ww)
    d['donor_router']=mixture(p2,l2,float(expit(f2@np.array(z['router']))))
    for k,(pm,jl) in d.items():results.setdefault(k,[]).append(metrics(pm,y,jl))
idx=np.random.default_rng(1216).integers(0,len(ids),(4000,len(ids)))
out={};contr={}
for k,vs in results.items():
    a=np.array(vs,dtype=float);out[k]=[float(x) for x in np.nanmean(a[:,:4],axis=0)]+[float(a[:,4].sum()/a[:,6].sum()),float(a[:,5].sum()/a[:,6].sum())]
    delta=np.array(results['equal_mix'],dtype=float)[:,0]-a[:,0];contr[k]=[float(delta.mean()),*np.quantile(delta[idx].mean(1),[.025,.975]).tolist()]
r={'status':'PARTIAL_SCHEDULED_COARSE_PROXY_NO_PROMOTION','people':len(ids),'rows':rows,'observed':len(seen),'query_slots':len(ids)*42,'query_observed':int(sum((people[i][42:]!=5).sum() for i in ids)),'support_observed':int(sum((people[i][:42]!=5).sum() for i in ids)),'source_sha':sha(P/'target.csv'),'params_sha':sha(P/'params.json'),'code_sha':sha(P/'transfer.py'),'protocol_sha':sha(P/'protocol.md'),'shared_updates':0,'future_checks':len(ids),'metric_order':['joint_nll','marginal_nll','missing_brier','observed_person_mae_categories','observed_90_coverage','observed_interval_width'],'metrics':out,'equal_minus':contr,'router_weight_range':[min(weights),max(weights)],'python':platform.python_version(),'numpy':np.__version__,'scipy':__import__('scipy').__version__}
(P/'receipt.json').write_text(json.dumps(r,sort_keys=True,indent=2)+'\n');print(json.dumps(r))
