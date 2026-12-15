from fetch import *
import math,time,tempfile
import numpy as np
from models.manager.product.twin_memory import LocalTwinMemory
t=time.monotonic()
def parse(rows):
 ts=[float(r['onset']) for r in rows]
 check(len(rows)>20 and all(a<b for a,b in zip(ts,ts[1:])),'onset')
 check(max(float(r['onset'])+float(r['duration']) for r in rows[:20])<=ts[20]+1e-8,'availability')
 out=[]
 for r in rows:
  c={'congruent':0,'incongruent':1}[r['condition']]
  k=r['key_press']; a=int(float(r['correct']))
  if k=='-1':
   check(a==0 and r['response_time'] in ('n/a',''),'omission schema')
   out.append((c,2,None))
  else:
   check(k in ('71','82','89') and a in (0,1),'response schema')
   y=float(r['response_time']);check(math.isfinite(y) and 0<y,'RT range')
   out.append((c,0 if a else 1,math.log(y)))
   if len(out)<=20:check(float(r["onset"])+y<=ts[20]+1e-8,"actual response availability")
 return out
train0=people[:30]; dev0=people[30:40]
check(not set(train0)&set(dev0),'split')
train=[parse(r) for r in batch(train0)]
# Fit before fetching development.
counts=np.ones((2,3)); pool=[[],[]]; cells=[[[],[]],[[],[]]]
for g in train:
 for c,a,y in g:
  counts[c,a]+=1
  if y is not None:pool[c].append(y);cells[c][a].append(y)
p=counts/counts.sum(axis=1,keepdims=True)
mu=np.array([np.mean(v) for v in pool]); v=np.array([np.var(x) for x in pool])
cm=np.empty((2,2));cv=np.empty((2,2))
for c in range(2):
 for a in range(2):
  x=np.array(cells[c][a]); n=len(x)
  cm[c,a]=(x.sum()+20*mu[c])/(n+20)
  cv[c,a]=max(1e-6,((x*x).sum()+20*(v[c]+mu[c]**2))/(n+20)-cm[c,a]**2)
def residual(kind,g):
 return [(y-(cm[c,a] if kind=='joint' else mu[c]),cv[c,a] if kind=='joint' else v[c]) for c,a,y in g if y is not None]
def between(kind):
 m=[];noise=[]
 for g in train:
  rs=residual(kind,g); z=sum(1/w for _,w in rs)
  m.append(sum(y/w for y,w in rs)/z);noise.append(1/z)
 return max(1e-6,float(np.var(m,ddof=1)-np.mean(noise)))
b={k:between(k) for k in ('joint','factor')}
pars=dict(p=p.tolist(),mu=mu.tolist(),v=v.tolist(),cm=cm.tolist(),cv=cv.tolist(),b=b)
raw=(json.dumps(pars,sort_keys=True)+'\n').encode();(ROOT/'params.json').write_bytes(raw)
check(json.loads((ROOT/'params.json').read_bytes())==pars,'reload')
dev=[parse(r) for r in batch(dev0)]
def predict(kind,s):
 q=p.copy()
 if s:
  n=np.zeros((2,3))
  for c,a,y in s:n[c,a]+=1
  q=(20*p+n)/(20+n.sum(axis=1,keepdims=True))
 k='joint' if kind=='joint' else 'factor'
 rs=residual(k,s); pv=1/(1/b[k]+sum(1/w for _,w in rs)); off=pv*sum(y/w for y,w in rs)
 return q, (cm if k=='joint' else np.repeat(mu[:,None],2,axis=1))+off, (cv if k=='joint' else np.repeat(v[:,None],2,axis=1))+pv
def score(g,pr):
 q,m,vv=pr; out=[]
 for c,a,y in g:
  cat=-math.log(q[c,a]); br=float(np.sum((q[c]-np.eye(3)[a])**2))
  rt=0.;mae=cover=float('nan')
  if y is not None:
   d=y-m[c,a];var=vv[c,a]
   rt=.5*(math.log(2*math.pi*var)+d*d/var);mae=abs(d);cover=float(mae<=1.6448536269514722*math.sqrt(var))
  out.append([cat+rt,cat,br,rt,mae,cover])
 return np.array(out)
names=['population_factor','population_joint','own_factor','own_joint','wrong_joint']; results={k:[] for k in names}; parity=0; stored=deleted=0
with tempfile.TemporaryDirectory(dir=ROOT) as d:
 path=str(pathlib.Path(d)/'memory.sqlite');mem=LocalTwinMemory(path)
 for i,g in enumerate(dev):
  for row in g[:20]:mem.remember('research-'+str(i),json.dumps({'ctx':'stroop','row':row}));stored+=1
 mem._conn.close();mem=LocalTwinMemory(path)
 def recall(i):return [tuple(json.loads(x)['row']) for x in mem.recall('research-'+str(i),'stroop',limit=20)]
 for i,g in enumerate(dev):
  s=recall(i);check(s==g[:20][::-1],'memory parity'); query=g[20:]
  a=predict('joint',s);d=predict('joint',g[:20]);parity=max(parity,max(float(np.max(np.abs(x-y))) for x,y in zip(a,d)))
  for name,kind,ss in [('population_factor','factor',[]),('population_joint','joint',[]),('own_factor','factor',s),('own_joint','joint',s)]:results[name].append(score(query,predict(kind,ss)))
  results['wrong_joint'].append(np.mean([score(query,predict('joint',recall((i+j)%len(dev)))) for j in range(1,6)],axis=0))
 for i in range(len(dev)):
  mem.delete('research-'+str(i));check(not recall(i),'delete');deleted+=1
 mem._conn.close()
metrics={k:np.nanmean(np.concatenate(vv),axis=0).tolist() for k,vv in results.items()}
rng=np.random.default_rng(42); inds=rng.integers(0,len(dev),(4000,len(dev)))
ci={}
for a,z in [('own_joint','population_joint'),('own_joint','own_factor'),('own_joint','wrong_joint'),('population_joint','population_factor')]:
 delta=np.array([(x[:,0]-y[:,0]).mean() for x,y in zip(results[a],results[z])])
 ci[a+'-'+z]=[float(delta.mean()),*np.quantile(delta[inds].mean(axis=1),[.025,.975]).tolist()]
def counts_of(gs):return np.bincount([a for g in gs for c,a,y in g],minlength=3).tolist()
receipt=dict(status='PARTIAL_DEVELOPMENT_NO_PROMOTION',revision=REV,train_people=len(train),dev_people=len(dev),train_outcomes=counts_of(train),support_outcomes=counts_of([g[:20] for g in dev]),query_outcomes=counts_of([g[20:] for g in dev]),metric_order=['joint_nll','categorical_nll','multiclass_brier','rt_nll_per_planned_trial','log_mae_responded','coverage90_responded'],metrics=metrics,paired_ci=ci,params_sha256=hashlib.sha256(raw).hexdigest(),native_stored=stored,native_deleted=deleted,native_max_error=parity,seconds=time.monotonic()-t)
(ROOT/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt,indent=2))
