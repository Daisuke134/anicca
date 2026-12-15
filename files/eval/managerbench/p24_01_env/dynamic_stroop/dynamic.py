import numpy as np, math, json, time, hashlib, pathlib
from fetch import *
started=time.monotonic()
# Reuse the exact prior parser and fixed statistical baseline, without its original evaluation or product import.
source=(ROOT/'experiment_prior.py').read_text(); segment=source[source.index('def parse('):source.index('dev=[parse')];exec(segment)
# prior code above fits train only and writes prior parameters. Now define same personal baseline.
def personal(s):
 n=np.zeros((2,3))
 for c,a,y in s:n[c,a]+=1
 q=(20*p+n)/(20+n.sum(axis=1,keepdims=True));rs=residual('factor',s);pv=1/(1/b['factor']+sum(1/w for _,w in rs));off=pv*sum(y/w for y,w in rs);return q,off,pv

def arrays(gs):
 rows=[]
 for g in gs:
  _,off,_=personal(g[:20]);rows.append([(c,a,0 if y is None else y-mu[c]-off) for c,a,y in g[20:]])
 z=np.array(rows);return z[:,:,0].astype(int),z[:,:,1].astype(int),z[:,:,2]
C,A,Y=arrays(train);N,T=C.shape;K=2
pi=np.array([.5,.5]);P=np.array([[.9,.1],[.1,.9]]);Q=np.repeat(p[None,:,:],K,axis=0);M=np.stack([np.full(2,-.1),np.full(2,.1)]);V=np.repeat(v[None,:],K,axis=0)
def emissions(C,A,Y,Q,M,V):
 E=Q[:,C,A].transpose(1,2,0);m=M[:,C].transpose(1,2,0);vv=V[:,C].transpose(1,2,0);return np.maximum(1e-300,E*np.where((A!=2)[:,:,None],np.exp(-.5*(np.log(2*np.pi*vv)+(Y[:,:,None]-m)**2/vv)),1))
def fb(E,pi,P):
 n,t,k=E.shape;f=np.empty_like(E);sc=np.empty((n,t));x=E[:,0]*pi;sc[:,0]=x.sum(1);f[:,0]=x/sc[:,0,None]
 for i in range(1,t):
  x=(f[:,i-1]@P)*E[:,i];sc[:,i]=x.sum(1);f[:,i]=x/sc[:,i,None]
 back=np.ones_like(E)
 for i in range(t-2,-1,-1):back[:,i]=(E[:,i+1]*back[:,i+1])@P.T/sc[:,i+1,None]
 gamma=f*back;gamma/=gamma.sum(2,keepdims=True);xi=np.zeros((k,k))
 for i in range(t-1):
  x=f[:,i,:,None]*P[None,:,:]*(E[:,i+1]*back[:,i+1])[:,None,:];x/=x.sum((1,2),keepdims=True);xi+=x.sum(0)
 return gamma,xi,float(np.log(sc).sum())
trace=[]
for step in range(30):
 G,X,ll=fb(emissions(C,A,Y,Q,M,V),pi,P);trace.append(ll);pi=G[:,0].sum(0)+1;pi/=pi.sum();P=X+1;P/=P.sum(1,keepdims=True)
 for k in range(K):
  for c in range(2):
   w=G[:,:,k]*(C==c);cnt=np.array([(w*(A==a)).sum()+1 for a in range(3)]);Q[k,c]=cnt/cnt.sum();w=w*(A!=2);M[k,c]=(w*Y).sum()/w.sum();V[k,c]=max(1e-4,(w*(Y-M[k,c])**2).sum()/w.sum())
stationary=np.array([P[1,0],P[0,1]]);stationary/=stationary.sum(); params=dict(pi=pi.tolist(),transition=P.tolist(),categorical=Q.tolist(),residual_mean=M.tolist(),residual_variance=V.tolist(),static=pars,stationary=stationary.tolist());raw=(json.dumps(params,sort_keys=True)+'\n').encode();(ROOT/'dynamic-params.json').write_bytes(raw);check(json.loads(raw)==json.loads((ROOT/'dynamic-params.json').read_bytes()),'reload')
# Development data first accessed after fitting.
dev=[parse(r) for r in batch(dev0)]
def gauss(y,m,v):return np.exp(-.5*(np.log(2*np.pi*v)+(y-m)**2/v))
def mix_score(weights,q,m,vv,a,y):
 cat=weights@q;cp=cat[a];j=cp if y is None else float((weights*q[:,a])@gauss(y,m,vv));br=float(np.sum((cat-np.eye(3)[a])**2));pit=float('nan') if y is None else sum(float(weights[k]*q[k,a]/cp)*.5*(1+math.erf((y-float(m[k]))/math.sqrt(2*float(vv[k])))) for k in range(len(weights)))
 return [-math.log(j),-math.log(cp),br,*cat.tolist(),pit]

def pred_static(g,online=False,pop=False):
 out=[];s=[] if pop else list(g[:20]);
 for c,a,y in g[20:]:
  q,o,pv=personal(s);out.append(mix_score(np.ones(1),q[c][None,:],np.array([mu[c]+o]),np.array([v[c]+pv]),a,y))
  if online:s.append((c,a,y))
 return np.array(out)
def pred_hmm(g,mode):
 q,o,pv=personal(g[:20]);w=pi.copy();out=[]
 for t,(c,a,y) in enumerate(g):
  if mode=='iid':w=stationary.copy()
  else:
   if t:w=w@P
  m=mu[c]+o+M[:,c];vv=V[:,c]+pv;qc=Q[:,c]
  if t>=20:out.append(mix_score(w,qc,m,vv,a,y))
  if t<20 or mode=='filtered':
   e=qc[:,a]*(1 if y is None else gauss(y,m,vv));w=w*e;w/=w.sum()
 return np.array(out)
results={k:[] for k in ('population','static_personal','online_personal','iid','hmm_filtered','hmm_open')}
for g in dev:
 for k in results:
  r=pred_static(g,pop=k=='population',online=k=='online_personal') if k in ('population','static_personal','online_personal') else pred_hmm(g,{'iid':'iid','hmm_filtered':'filtered','hmm_open':'open'}[k]);results[k].append(r)
# Independent scalar mixture check and causal prefix invariance.
checks=0;maxerr=0.0
for g in dev:
 c,a,y=g[20];q,o,pv=personal(g[:20]);mm=mu[c]+o+M[:,c];vv=V[:,c]+pv
 terms=[float(stationary[k]*Q[k,c,a])*(1 if y is None else math.exp(-.5*(math.log(2*math.pi*float(vv[k]))+(y-float(mm[k]))**2/float(vv[k])))) for k in range(2)]
 err=abs(-math.log(sum(terms))-pred_hmm(g,'iid')[0,0]);maxerr=max(maxerr,err);check(err<1e-12,'scalar');checks+=1
 g2=list(g);c,a,y=g2[35];g2[35]=(c,(a+1)%3,None if (a+1)%3==2 else 0.)
 check(np.array_equal(pred_hmm(g,'filtered')[:15],pred_hmm(g2,'filtered')[:15],equal_nan=True),'future leakage');checks+=1
metrics={k:np.concatenate(z)[:,:3].mean(0).tolist() for k,z in results.items()}
labels=np.array([a for g in dev for c,a,y in g[20:]]);cal={}
for k,z in results.items():
 arr=np.concatenate(z);pr=arr[:,3:6];pit=arr[:,6];ece=[]
 for j in range(3):
  e=0.
  for l in range(10):
   mask=(pr[:,j]>=l/10)&(pr[:,j]<(l+1)/10 if l<9 else pr[:,j]<=1)
   if mask.any():e+=mask.mean()*abs(float(pr[mask,j].mean()-(labels[mask]==j).mean()))
  ece.append(e)
 cal[k]=dict(classwise_ece10=ece,expected_counts=pr.sum(0).tolist(),actual_counts=np.bincount(labels,minlength=3).tolist(),rt_conditional_coverage90=float(np.mean((pit[np.isfinite(pit)]>=.05)&(pit[np.isfinite(pit)]<=.95))))
rng=np.random.default_rng(42);idx=rng.integers(0,len(dev),(2000,len(dev)));ci={}
for k in ('static_personal','online_personal','iid','hmm_open'):
 d=np.array([(x[:,0]-y[:,0]).mean() for x,y in zip(results['hmm_filtered'],results[k])]);ci[k]=[float(d.mean()),*np.quantile(d[idx].mean(1),[.025,.975]).tolist()]
receipt=dict(status='PARTIAL_DEVELOPMENT_ONLY',source=REV,train_people=len(train),dev_people=len(dev),train_query=N*T,dev_query=sum(len(g)-20 for g in dev),em_iterations=30,train_ll_first=trace[0],train_ll_last=trace[-1],train_ll_final=fb(emissions(C,A,Y,Q,M,V),pi,P)[2],causal_and_scalar_checks=checks,scalar_max_error=maxerr,metric_order=['joint_nll','category_nll','brier'],metrics=metrics,calibration=cal,filtered_minus=ci,params_sha256=hashlib.sha256(raw).hexdigest(),transition=P.tolist(),residual_mean=M.tolist(),seconds=time.monotonic()-started)
(ROOT/'dynamic-receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt,indent=2))
