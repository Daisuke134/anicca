import fetch_dynamic as f
import pathlib,csv,json,collections,math,hashlib,time
import numpy as np
R=pathlib.Path(__file__).parent
def ck(x,m):
 if not x: raise ValueError(m)
def parse(pid):
 b=(R/'baseline_dev'/(pid+'.tsv')).read_bytes();x=f.by[pid]
 ck(hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==x['sha'],'blob')
 rows=list(csv.DictReader(b.decode().splitlines(),delimiter='\t')); out=[];a=collections.Counter()
 times=np.array([float(r['onset']) for r in rows]);ck(np.all(np.diff(times)>=0),'ordered')
 for i,r in enumerate(rows):
  typ=r['trial_type']
  if typ not in ('INK','COLOR_NAME'):continue
  c=int(2*(typ=='COLOR_NAME')+(r['stroop_condition']=='Incongruent')); ck(r['stroop_condition'] in ('Neutral','Incongruent'),'condition')
  on=float(r['onset']);end=on+float(r['duration']); label={'hit':0,'incorrect':1,'miss':2}[r['response_type']]
  rs=[]
  for s in rows[i+1:]:
   if s['trial_type']!='RESPONSE':break
   rs.append(s)
  # independent interval scan by timestamp, not row adjacency
  rs2=[s for s in rows if s['trial_type']=='RESPONSE' and on<float(s['onset'])<=end+.001]
  ck(rs==rs2,'independent window discrepancy')
  a['stimuli']+=1;a['author_'+r['response_type']]+=1
  expected=r['stim_color(eng)' if typ=='INK' else 'stim_text(eng)'];ck(expected in ('red','green','blue','yellow'),'expected')
  valid=[s for s in rs if s['response_color'] in ('red','green','blue','yellow')]
  if len(rs)!=1 or len(valid)!=1 or label==2:
   a['masked']+=1;a['multiple' if len(rs)>1 else 'other_ambiguous']+=1
   if len(rs)>1:
    a['first_color_known']+=int(rs[0]['response_color'] in ('red','green','blue','yellow'))
    a['later_correct']+=int(any(s['response_color']==expected for s in rs[1:]))
   out.append((c,-1,None));continue
  rt=float(rs[0]['onset'])-on;ck(0<rt<=end-on+.001,'rt')
  ck((rs[0]['response_color']==expected)==(label==0),'label')
  a['verified']+=1;out.append((c,label,math.log(rt)))
 ck(len(out)==144,'observed trial count');return out,a
people=f.people[:36];ck(len(people)==36 and len(f.people)==52,'split')
parsed=[parse(p) for p in people];audit=sum((a for g,a in parsed),collections.Counter());print('audit',dict(audit))
train=[g for g,a in parsed[:24]];dev=[g for g,a in parsed[24:]]
n=np.zeros((4,2));ys=[[[] for c in range(4)] for g in train]
for i,g in enumerate(train):
 for c,a,y in g:
  if a>=0:n[c,a]+=1;ys[i][c].append(y)
p=(n+1)/(n.sum(1,keepdims=True)+2)
mu=np.array([np.mean([y for g in ys for y in g[c]]) for c in range(4)])
v=np.array([max(1e-4,sum(sum((np.array(g[c])-np.mean(g[c]))**2) for g in ys)/sum(len(g[c])-1 for g in ys)) for c in range(4)])
means=np.array([np.mean([y-mu[c] for c,a,y in g if a>=0]) for g in train])
noise=np.mean([sum(v[c] for c,a,y in g if a>=0)/(sum(a>=0 for c,a,y in g)**2) for g in train])
b=max(1e-4,float(np.var(means,ddof=1)-noise))
def personal(hist):
 nn=np.zeros((4,2));s=0.;precision=1/b
 for c,a,y in hist:
  if a<0:continue
  nn[c,a]+=1;s+=(y-mu[c])/v[c];precision+=1/v[c]
 return (20*p+nn)/(20+nn.sum(1,keepdims=True)),s/precision,1/precision
# reuse exact prior forward-backward kernel, extracted without executing prior top-level experiment
src=(R/'dynamic.py').read_text()
exec(src[src.index('def fb('):src.index('trace=[]')])
def emission(C,A,Y,Q,M,V):
 E=Q[:,C,np.maximum(A,0)].transpose(1,2,0);m=M[:,C].transpose(1,2,0);vv=V[:,C].transpose(1,2,0)
 E=E*np.exp(-.5*(np.log(2*np.pi*vv)+(Y[:,:,None]-m)**2/vv))
 return np.where((A<0)[:,:,None],1.,np.maximum(E,1e-300))
def arr(gs):
 z=[]
 for g in gs:
  _,o,_=personal(g[:20]);z.append([(c,a,0 if y is None else y-mu[c]-o) for c,a,y in g[20:]])
 z=np.array(z);return z[:,:,0].astype(int),z[:,:,1].astype(int),z[:,:,2]
C,A,Y=arr(train);pi=np.array([.5,.5]);P=np.array([[.9,.1],[.1,.9]]);Q=np.repeat(p[None,:,:],2,axis=0);M=np.stack([np.full(4,-.1),np.full(4,.1)]);V=np.repeat(v[None,:],2,axis=0)
trace=[]
for i in range(30):
 G,X,ll=fb(emission(C,A,Y,Q,M,V),pi,P);trace.append(ll);pi=G[:,0].sum(0)+1;pi/=pi.sum();P=X+1;P/=P.sum(1,keepdims=True)
 for k in range(2):
  for c in range(4):
   w=G[:,:,k]*(C==c)*(A>=0);cnt=np.array([(w*(A==a)).sum()+1 for a in range(2)]);Q[k,c]=cnt/cnt.sum()
   M[k,c]=(w*Y).sum()/w.sum();V[k,c]=max(1e-4,(w*(Y-M[k,c])**2).sum()/w.sum())
stat=np.array([P[1,0],P[0,1]]);stat/=stat.sum()
params=dict(p=p.tolist(),mu=mu.tolist(),v=v.tolist(),b=b,pi=pi.tolist(),transition=P.tolist(),categorical=Q.tolist(),residual_mean=M.tolist(),residual_variance=V.tolist())
raw=(json.dumps(params,sort_keys=True)+'\n').encode();(R/'params.json').write_bytes(raw);ck(json.loads((R/'params.json').read_bytes())==params,'reload')
def score(g,mode):
 hist=list(g[:20]) if mode!='population' else [];q,o,pv=personal(hist);w=pi.copy();out=[]
 for t,(c,a,y) in enumerate(g):
  if mode in ('hmm','iid','open'):
   if mode=='iid':w=stat.copy()
   elif t:w=w@P
   qc=Q[:,c];m=mu[c]+o+M[:,c];vv=V[:,c]+pv;weights=w
  else:
   if t<20:continue
   q,o,pv=personal(hist);qc=q[c][None,:];m=np.array([mu[c]+o]);vv=np.array([v[c]+pv]);weights=np.ones(1)
  if a<0:continue
  dens=np.exp(-.5*(np.log(2*np.pi*vv)+(y-m)**2/vv));cat=weights@qc;cp=cat[a];joint=float((weights*qc[:,a])@dens)
  if t>=20:
   pit=sum(float(weights[k]*qc[k,a]/cp)*.5*(1+math.erf((y-float(m[k]))/math.sqrt(2*float(vv[k])))) for k in range(len(weights)))
   out.append([-math.log(joint),-math.log(cp),float(np.sum((cat-np.eye(2)[a])**2)),int(.05<=pit<=.95)])
  if mode in ('hmm','open') and (t<20 or mode=='hmm'):w=w*qc[:,a]*dens;w/=w.sum()
  if mode=='online' and t>=20:hist.append((c,a,y))
 return np.array(out)
modes=['population','static','online','iid','hmm','open'];results={m:[score(g,m) for g in dev] for m in modes}
metrics={m:np.concatenate(r).mean(0).tolist() for m,r in results.items()}
checks=0
for g in dev:
 g2=list(g);c,a,y=g2[60];g2[60]=(c,a, y+.5 if y is not None else y)
 for m in modes:
  n0=sum(a>=0 for c,a,y in g[20:60]);ck(np.array_equal(score(g,m)[:n0],score(g2,m)[:n0]),'future');checks+=1
rng=np.random.default_rng(42);idx=rng.integers(0,len(dev),(2000,len(dev)));ci={}
for m in ['static','online','iid','open']:
 d=np.array([(x[:,0]-y[:,0]).mean() for x,y in zip(results['hmm'],results[m])]);ci[m]=[float(d.mean()),*np.quantile(d[idx].mean(1),[.025,.975]).tolist()]
receipt=dict(status='PARTIAL_DEVELOPMENT_ONLY',source=f.REV,prior_dynamic_source='ba3a60bbe060af85ce54e033a47920bf585847d1',numpy=np.__version__,audit=dict(audit),train_people=len(train),dev_people=len(dev),protected_people=16,train_planned=sum(len(g) for g in train),dev_query_planned=sum(len(g)-20 for g in dev),dev_query_scored=sum(len(z) for z in results['hmm']),train_masked=sum(a<0 for g in train for c,a,y in g),dev_masked=sum(a<0 for g in dev for c,a,y in g),metrics_order=['joint_nll','category_nll','brier','rt_coverage90'],metrics=metrics,hmm_minus=ci,em_iterations=30,train_ll_first=trace[0],train_ll_last=trace[-1],transition=P.tolist(),causal_prefix_checks=checks,params_sha256=hashlib.sha256(raw).hexdigest(),raw_data_published=False)
(R/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt,indent=2))

