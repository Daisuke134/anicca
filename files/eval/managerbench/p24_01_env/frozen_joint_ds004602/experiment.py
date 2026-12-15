import csv,io,json,math,hashlib,time,tempfile,pathlib,urllib.request,concurrent.futures,collections
import numpy as np
from models.manager.product.twin_memory import LocalTwinMemory
ROOT=pathlib.Path(__file__).resolve().parent
REV='14f332fc0b94fedb57f224b9ecb2ed3dcd2a6137'
def check(x,msg):
 if not x: raise ValueError(msg)
raw=(ROOT/'params.json').read_bytes()
check(hashlib.sha256(raw).hexdigest()=='7f754fbbd143f9d8d5478287f4e3344e998c4fb0728da97ffbc0a63d01a1cb49','params')
pars=json.loads(raw); p,mu,v,cm,cv=[np.array(pars[k]) for k in ('p','mu','v','cm','cv')]; b=pars['b']
def residual(kind,g):
 return [(y-(cm[c,a] if kind=='joint' else mu[c]),cv[c,a] if kind=='joint' else v[c]) for c,a,y in g if y is not None]
def predict(kind,s):
 q=p.copy(); n=np.zeros((2,3))
 for c,a,y in s:n[c,a]+=1
 q=(20*p+n)/(20+n.sum(axis=1,keepdims=True))
 rs=residual(kind,s); pv=1/(1/b[kind]+sum(1/w for _,w in rs)); off=pv*sum(y/w for y,w in rs)
 return q,(cm if kind=='joint' else np.repeat(mu[:,None],2,axis=1))+off,(cv if kind=='joint' else np.repeat(v[:,None],2,axis=1))+pv
def score(g,pr):
 q,m,vv=pr; out=[]
 for c,a,y in g:
  cat=-math.log(q[c,a]); br=float(np.sum((q[c]-np.eye(3)[a])**2))
  rt=0.;mae=cover=cc=cb=cj=float('nan')
  if y is not None:
   d=y-m[c,a];var=vv[c,a];rt=.5*(math.log(2*math.pi*var)+d*d/var);mae=abs(d);cover=float(mae<=1.6448536269514722*math.sqrt(var))
   qq=q[c,:2]/q[c,:2].sum();cc=-math.log(qq[a]);cb=float(np.sum((qq-np.eye(2)[a])**2));cj=cc+rt
  out.append([cj,cc,cb,mae,cover,cat+rt,cat,br])
 return np.array(out)
def parse(data):
 rows=list(csv.DictReader(io.StringIO(data.decode()),delimiter='\t')); ts=[float(r['onset']) for r in rows]
 check(all(a<=b for a,b in zip(ts,ts[1:])),'nonmonotone')
 labels=[r['trial_type'] for r in rows]; check(set(labels)<=set(['con','inc','neu','cor','err','boundary']),'unknown marker')
 si=[i for i,x in enumerate(labels) if x in ('con','inc','neu')];out=[];cnt=collections.Counter()
 for i,j in zip(si,si[1:]):
  if labels[i]=='neu':cnt['neutral']+=1;continue
  if 'boundary' in labels[i+1:j]:cnt['boundary']+=1;continue
  r=[k for k in range(i+1,j) if labels[k] in ('cor','err')]
  if len(r)>1:cnt['multiple']+=1;continue
  c=int(labels[i]=='inc')
  if not r:out.append((c,2,None));continue
  k=r[0];rt=ts[k]-ts[i]
  if not 0<rt<ts[j]-ts[i]:cnt['invalid_rt']+=1;continue
  out.append((c,int(labels[k]=='err'),math.log(rt)))
 cnt['terminal_stimulus']=int(bool(si))
 return out,cnt
def main():
 t=time.monotonic();tree=json.loads((ROOT/'tree.json').read_text())['tree'];files=[x for x in tree if x['path'].endswith('_task-stroop_events.tsv')]
 check(len(files)==182 and len({x['path'].split('/')[0] for x in files})==182,'unique people')
 def fetch(x):
  url='https://raw.githubusercontent.com/OpenNeuroDatasets/ds004602/'+REV+'/'+x['path']
  with urllib.request.urlopen(url,timeout=20) as r:data=r.read()
  check(hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()==x['sha'],'blob')
  return parse(data)
 with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex: records=list(ex.map(fetch,files))
 audit=collections.Counter(); gs=[]
 for g,cnt in records:
  audit.update(cnt)
  if len(g)>20 and any(y is not None for _,_,y in g[20:]):gs.append(g)
  else:audit['ineligible_people']+=1
 names=['population_factor','population_joint','own_factor','own_joint','wrong_joint']; results={k:[] for k in names}; parity=0;stored=deleted=0
 with tempfile.TemporaryDirectory(dir=ROOT) as d:
  path=str(pathlib.Path(d)/'memory.sqlite');mem=LocalTwinMemory(path)
  for i,g in enumerate(gs):
   for row in g[:20]:mem.remember('research-'+str(i),json.dumps({'ctx':'stroop','row':row}));stored+=1
  mem._conn.close();mem=LocalTwinMemory(path)
  def recall(i):return [tuple(json.loads(x)['row']) for x in mem.recall('research-'+str(i),'stroop',limit=20)]
  for i,g in enumerate(gs):
   s=recall(i);check(s==g[:20][::-1],'memory parity');query=g[20:]
   a=predict('joint',s);d=predict('joint',g[:20]);parity=max(parity,max(float(np.max(np.abs(x-y))) for x,y in zip(a,d)))
   for name,kind,ss in [('population_factor','factor',[]),('population_joint','joint',[]),('own_factor','factor',s),('own_joint','joint',s)]:results[name].append(score(query,predict(kind,ss)))
   results['wrong_joint'].append(np.mean([score(query,predict('joint',recall((i+j)%len(gs)))) for j in range(1,6)],axis=0))
  for i in range(len(gs)):
   mem.delete('research-'+str(i));check(not recall(i),'delete');deleted+=1
  mem._conn.close()
 metrics={k:np.nanmean(np.concatenate(vv),axis=0).tolist() for k,vv in results.items()}
 rng=np.random.default_rng(42);inds=rng.integers(0,len(gs),(4000,len(gs)));ci={}
 for a,z in [('own_joint','population_joint'),('own_joint','own_factor'),('own_joint','wrong_joint'),('population_joint','population_factor')]:
  for j in (0,1,5,6):
   delta=np.array([np.nanmean(x[:,j]-y[:,j]) for x,y in zip(results[a],results[z])])
   ci[a+'-'+z+':'+str(j)]=[float(delta.mean()),*np.quantile(delta[inds].mean(axis=1),[.025,.975]).tolist()]
 def counts(gs):return np.bincount([a for g in gs for c,a,y in g],minlength=3).tolist()
 receipt=dict(status='PARTIAL_FROZEN_RESPONSE_CONDITIONAL_NO_PROMOTION',revision=REV,files=len(files),eligible_people=len(gs),audit=dict(audit),support_outcomes=counts([g[:20] for g in gs]),query_outcomes=counts([g[20:] for g in gs]),metric_order=['response_cond_joint_nll','response_cond_cat_nll','response_cond_brier','log_mae','coverage90','marker_joint_nll','marker_cat_nll','marker_brier'],metrics=metrics,paired_ci=ci,params_sha256=hashlib.sha256(raw).hexdigest(),native_stored=stored,native_deleted=deleted,native_max_error=parity,seconds=time.monotonic()-t)
 (ROOT/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt,indent=2))
if __name__=='__main__':main()
