import csv, pathlib, json, hashlib, collections, math, time
import numpy as np
from latent import predict
D=pathlib.Path(__file__).parent
def req(ok,msg):
 if not ok: raise ValueError(msg)
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):
 groups={}
 with p.open() as f:
  for r in csv.DictReader(f,delimiter='\t'):
   k=tuple(int(r[x]) for x in ('Block Repeat Num','Block','Trial'))
   v=(int(r['PressedTask']),int(r['ImgType']))
   b=int(r['PressedC']); req(b in (-1,49),'unknown press code')
   if k not in groups: groups[k]=[v,False,0]
   req(groups[k][0]==v,'inconsistent stimulus in repeated trial')
   groups[k][1]|=b==49; groups[k][2]+=1
 for block in set(k[:2] for k in groups):
  t=sorted(k[2] for k in groups if k[:2]==block)
  req(t==list(range(1,max(t)+1)),'noncontiguous trials')
 seq=[int(v[1]) for k,v in sorted(groups.items()) if v[0][0]==v[0][1]]
 req(len(seq)>=90,'short go sequence')
 return seq[:90],len(groups),sum(v[2]-1 for v in groups.values()),len(seq)
def main():
 t0=time.monotonic()
 files=sorted((D/'data').glob('*.tsv')); req(len(files)==28,'file count')
 data=[read(p) for p in files]; y=np.array([x[0] for x in data],int)
 w=json.loads((D/'weights.json').read_text()); req(sha(D/'weights.json')=='796bfd1f2ee54fefc938d2f5bfaef42c2ac40254a587d6f6b312aff5730481d9','weights mismatch')
 rr=json.loads((D/'rare-receipt.json').read_text()); p0=1-rr['metrics']['held_schedule']['constant']['bins'][0]['expected']; trans=np.array(rr['population_response_transition'])
 keys=['constant','beta','markov','hmm','age3']
 def pred(v):
  n,T=v.shape
  a=np.full((n,T),p0); b=a.copy(); m=a.copy(); cnt=np.zeros((n,2,2)); c=np.zeros(n); ix=np.arange(n)
  for j in range(T):
   b[:,j]=(c+20*p0)/(j+20)
   if j:
    prev=v[:,j-1]; row=cnt[ix,prev]; m[:,j]=(row[:,1]+20*trans[prev])/(row.sum(1)+20)
    cnt[ix,prev,v[:,j]]+=1
   c+=v[:,j]
  return {'constant':a,'beta':b,'markov':m,**{k:predict(v,w['models'][k]) for k in ('hmm','age3')}}
 preds=pred(y); z=y[:,20:]; no=1-z
 def loss(p): return -np.where(z,np.log(p),np.log1p(-p))
 def ap(p):
  a=(1-p).ravel(); b=no.ravel(); ix=np.argsort(-a,kind='stable'); a=a[ix]; b=b[ix]; ends=np.r_[np.flatnonzero(a[:-1]!=a[1:]),len(a)-1]; hit=np.cumsum(b)[ends]; return float(np.sum(np.diff(np.r_[0,hit])*hit/(ends+1))/b.sum()) if b.sum() else None
 def ece(p):
  q=1-p; bins=np.minimum((q*10).astype(int),9)
  return float(sum(abs(q[bins==i].sum()-no[bins==i].sum()) for i in range(10))/q.size)
 metrics={}; losses={}
 for k in keys:
  p=preds[k][:,20:]; L=loss(p); losses[k]=L.mean(1)
  metrics[k]={'nll':float(L.mean()),'brier':float(np.mean((p-z)**2)),'ap':ap(p),'ece':ece(p),'expected_omissions':float((1-p).sum())}
 # independent scalar filtering for both frozen models
 maxerr=0.
 for k in ('hmm','age3'):
  m=w['models'][k]; e=m['e']; A=m['A']
  for i,row in enumerate(y):
   q=list(m['pi'])
   for j,v in enumerate(row):
    p=sum(a*b for a,b in zip(q,e)); maxerr=max(maxerr,abs(p-preds[k][i,j]))
    q=[a*(b if v else 1-b) for a,b in zip(q,e)]; s=sum(q); q=[a/s for a in q]
    q=[sum(q[a]*A[a][b] for a in range(len(q))) for b in range(len(q))]
 req(maxerr<1e-12,'filter mismatch')
 v=y.copy();v[:,45:]=1-v[:,45:]; q=pred(v); prefix=max(float(np.max(abs(q[k][:,:46]-preds[k][:,:46]))) for k in keys);req(prefix==0,'future leakage')
 rng=np.random.default_rng(20261215); idx=rng.integers(len(y),size=(2000,len(y))); ci={}
 for k in keys:
  for b in ['beta','age3']:
   if k==b: continue
   diff=losses[k]-losses[b]; ci[k+'-'+b]=[float(diff.mean()),*np.quantile(diff[idx].mean(1),[.025,.975]).tolist()]
 def runs(a):
  out=np.zeros(5)
  for row in a:
   n=0
   for x in list(row)+[1]:
    if not x:n+=1
    elif n:out[min(n,5)-1]+=1;n=0
  return out/out.sum() if out.sum() else out
 truth=(1-z).sum(1); rt=runs(z)
 seeds=range(32); sim={k:[] for k in keys}
 for seed in seeds:
  u=np.random.default_rng(seed).random((len(y),70))
  for k in keys:
   h=np.zeros_like(y);h[:,:20]=y[:,:20]
   for t in range(20,90):
    h[:,t]=(u[:,t-20]<pred(h[:,:t+1])[k][:,t]).astype(int)
   s=h[:,20:]; c=(1-s).sum(1)
   sim[k].append([np.abs(np.sort(c)-np.sort(truth)).mean(),.5*abs(runs(s)-rt).sum(),(1-s).mean(),(1-s[:,30:]).mean(),np.abs(c-truth).mean()])
 out=dict(status='PARTIAL_CROSS_TASK_FROZEN_NO_PROMOTION',people=len(y),eval_trials=int(z.size),omissions=int(no.sum()),source_prior=p0,transition=trans.tolist(),raw_unique_trials=sum(a[1] for a in data),duplicate_press_rows=sum(a[2] for a in data),raw_go_opportunities=sum(a[3] for a in data),data_commit=(D/'data.sha').read_text().strip(),data_hashes={p.name:sha(p) for p in files},weights_sha=sha(D/'weights.json'),protocol_sha=sha(D/'protocol.md'),metrics=metrics,ci=ci,simulation=dict(columns=['count_w1','run_tv','omission_rate','late_rate','single_rollout_person_mae'],models={k:np.mean(sim[k],0).tolist() for k in keys}),actual_rate=float(no.mean()),actual_late_rate=float(no[:,30:].mean()),generated_trials=len(keys)*32*z.size,filter_error=maxerr,prefix_error=prefix,seconds=time.monotonic()-t0)
 (D/'receipt.json').write_text(json.dumps(out,indent=2,sort_keys=True)+'\n')
 print(json.dumps({k:v for k,v in out.items() if k!='data_hashes'},indent=2))
if __name__=='__main__':main()
