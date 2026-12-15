import csv,json,hashlib,re,math,pathlib,time
import numpy as np
D=pathlib.Path(__file__).parent
C=pathlib.Path.home()/'halo-training/research-cache/twin-ae844ad'
def require(x,msg):
 if not x: raise ValueError(msg)
def hashb(x):return hashlib.sha256(x).hexdigest()
def hashf(p):return hashb(p.read_bytes())
def canonical(x):return x.strip().removeprefix('pid_')
def sig(x):return 1/(1+np.exp(-np.clip(x,-35,35)))
def read(name):
 with (C/name).open() as f:
  r=csv.DictReader(f);out={}
  for row in r:
   k=canonical(row['pid']);require(k not in out,'duplicate PID')
   out[k]=row
 return out
expected={'wave1_3_response_label.csv':'4d735be9e5f00d072d17be25029cef524de9ec383911a4acc44f0b64a9c5818c','wave4_response_label.csv':'02eb7eeff000406ff70c954565dada7a4a8d997c2f8152aec8d32a1e719e3681','question_catalog.json':'e72e305f0c7c83bb990e97de4c0cf2c718ead18cc197239b7feeb354c9ac1bef'}
require(all(hashf(C/k)==v for k,v in expected.items()),'cache digest mismatch')
cat=json.loads((C/'question_catalog.json').read_text())
qs={q['QuestionID']:q for q in cat if q['QuestionID'].startswith('QID9_') and int(q['QuestionID'].split('_')[1]) not in {2,12,18,31,36}}
require(len(qs)==35,'item count')
order=sorted(qs,key=lambda k:hashb(('latent-20261214:'+k).encode()))
support,trainq,valq,testq=order[:12],order[12:24],order[24:29],order[29:]
parts=[support,trainq,valq,testq]
require(len(set(sum(parts,[])))==35,'item overlap')
h=read('wave1_3_response_label.csv'); y=read('wave4_response_label.csv')
require(set(h)==set(y) and len(h)==2058,'participant join')
pids=sorted(h,key=lambda k:hashb(('twin-env-v1:42:'+k).encode()))
splits=[pids[:1646],pids[1646:1852],pids[1852:]]
mapping={p:s for s,ps in zip(['train','validation','test'],splits) for p in ps}
split_hash=hashb(json.dumps(mapping,sort_keys=True,separators=(',',':')).encode())
require(split_hash=='7415fcbcbcaa602c2e3ad47a5c1dc5350854ba35aa2b738470ecaa576eb5c769','not canonical split')
def matrix(data,ids,items):
 a=[]
 for i in ids:
  row=[]
  for q in items:
   v=data[i][q]
   require(v in qs[q]['Options'],'invalid or missing binary value')
   row.append(float(v==qs[q]['Options'][0]))
  a.append(row)
 return np.array(a)
H=[matrix(h,ps,support) for ps in splits]
Y=[matrix(y,ps,qq) for ps,qq in zip(splits,[trainq,valq,testq])]
# item descriptors: metadata only, train-item scaling, no target item intercept
def rawfeat(q):
 t=qs[q]['QuestionText']; price=float(re.search(r'priced at: \$([\d.]+)',t).group(1).rstrip('.'))
 k=int(q.split('_')[1])
 nonfood=k in {3,8,14,17,24,33,40}
 return [math.log1p(price),float(nonfood)]
F0=np.array([rawfeat(q) for q in trainq]); center=F0.mean(0); scale=np.maximum(F0.std(0),.1)
F=[(np.array([rawfeat(q) for q in qq])-center)/scale for qq in [trainq,valq,testq]]
# rank-2 logistic factor analysis on historical support, no query outcomes or held respondents
rng=np.random.default_rng(20261214)
A=rng.normal(0,.1,(len(support),2)); T=rng.normal(0,.1,(len(splits[0]),2))
b=np.log((H[0].mean(0)+.001)/(1-H[0].mean(0)+.001))
for _ in range(600):
 e=sig(T@A.T+b)-H[0]
 dT=e@A/len(support)+.02*T
 dA=e.T@T/len(T)+.02*A
 db=e.mean(0)
 T-=.3*dT; A-=.3*dA;b-=.3*db
def infer(H):
 t=np.zeros((len(H),2))
 for _ in range(300):
  e=sig(t@A.T+b)-H
  t-=.3*(e@A/len(support)+.02*t)
 return t
L=[infer(v) for v in H]
def design(h,l,f,kind):
 p=h.mean(1)
 if kind=='item': z=np.zeros((len(h),0))
 elif kind=='memory':z=p[:,None]
 elif kind=='latent':z=np.column_stack((p,l))
 else:raise ValueError(kind)
 z=np.broadcast_to(z[:,None,:],(len(h),len(f),z.shape[-1]))
 f=np.broadcast_to(f[None,:,:],(len(h),len(f),f.shape[-1]))
 return np.concatenate((np.ones((*z.shape[:2],1)),z,f,(z[:,:,:,None]*f[:,:,None,:]).reshape(*z.shape[:2],-1)),axis=2)
def fit(x,y):
 x=x.reshape(-1,x.shape[-1]);yy=y.ravel();w=np.zeros(x.shape[-1])
 for _ in range(600):
  g=x.T@(sig(x@w)-yy)/len(yy);g[1:]+=.01*w[1:];w-=.2*g
 return w
W={k:fit(design(H[0],L[0],F[0],k),Y[0]) for k in ['item','memory','latent']}
pop=float(Y[0].mean())
def predict(h,l,f,w,pop):
 return {'uniform':np.full((len(h),len(f)),.5),'population':np.full((len(h),len(f)),pop),'personal':np.broadcast_to(((h.sum(1)+4*pop)/(h.shape[1]+4))[:,None],(len(h),len(f))),**{k:sig(design(h,l,f,k)@v) for k,v in w.items()}}
def loss(p,y):
 p=np.clip(p,1e-12,1-1e-12);return -y*np.log(p)-(1-y)*np.log1p(-p)
def score(p,y):
 ece=0
 # ECE computed explicitly
 for i in range(10):
  m=np.minimum((p*10).astype(int),9)==i
  if m.any():ece+=abs(p[m].mean()-y[m].mean())*m.mean()
 return {'nll':float(loss(p,y).mean()),'brier':float(((p-y)**2).mean()),'acc':float(((p>=.5)==y).mean()),'ece10':float(ece)}
V=predict(H[1],L[1],F[1],W,pop);val={k:score(v,Y[1]) for k,v in V.items()}
selected=min(val,key=lambda k:val[k]['nll'])
weights={'A':A.tolist(),'b':b.tolist(),'W':{k:v.tolist() for k,v in W.items()},'pop':pop,'center':center.tolist(),'scale':scale.tolist(),'support':support,'trainq':trainq,'valq':valq,'testq':testq,'selected':selected}
(D/'weights.json').write_text(json.dumps(weights,indent=2)+'\n')
# reload weights, score once
w=json.loads((D/'weights.json').read_text()); A=np.array(w['A']);b=np.array(w['b']);W={k:np.array(v) for k,v in w['W'].items()}
P=predict(H[2],infer(H[2]),F[2],W,w['pop'])
donor=np.roll(H[2],1,axis=0);DP=predict(donor,infer(donor),F[2],W,w['pop'])
# paired human retest reference only, never used as feature or training
retest=matrix(h,splits[2],testq)
test={k:score(v,Y[2]) for k,v in P.items()}
contrasts={}
for label,d in [('latent_minus_memory',loss(P['latent'],Y[2])-loss(P['memory'],Y[2])),('selected_minus_personal',loss(P[selected],Y[2])-loss(P['personal'],Y[2])),('latent_own_minus_donor',loss(P['latent'],Y[2])-loss(DP['latent'],Y[2])),('personal_own_minus_donor',loss(P['personal'],Y[2])-loss(DP['personal'],Y[2]))]:
 rr=np.random.default_rng(42); arr=[]
 for _ in range(4000):
  ii=rr.integers(len(d),size=len(d));jj=rr.integers(d.shape[1],size=d.shape[1]);arr.append(d[np.ix_(ii,jj)].mean())
 contrasts[label]={'delta':float(d.mean()),'crossed95':np.quantile(arr,[.025,.975]).tolist()}
# independent scalar NLL/Brier calculation on each held prediction
audit={}
for k,p in P.items():
 n=p.size; l=math.fsum(-math.log(float(a) if b else 1-float(a)) for a,b in zip(p.ravel(),Y[2].ravel()))/n
 br=math.fsum((float(a)-float(b))**2 for a,b in zip(p.ravel(),Y[2].ravel()))/n
 audit[k]=max(abs(l-test[k]['nll']),abs(br-test[k]['brier']))
require(max(audit.values())<1e-12,'audit discrepancy')
receipt={'status':'PARTIAL_DEVELOPMENT_ONLY','source_revision':'ae844ad12168c18d604fad0f68e1de8041cc23bf','source_hashes':expected,'split_sha256':split_hash,'respondents':[len(s) for s in splits],'items':[len(s) for s in parts],'cases':[int(a.size) for a in Y],'training_updates':2400,'support_inference_updates_per_split':300,'validation':val,'selected':selected,'test':test,'donor':{k:score(DP[k],Y[2]) for k in ['personal','memory','latent']},'human_retest_agreement':float((retest==Y[2]).mean()),'contrasts':contrasts,'audit_max':max(audit.values()),'audit_metrics':12,'weights_sha256':hashf(D/'weights.json'),'code_sha256':hashf(D/'latent.py'),'protocol_sha256':hashf(D/'protocol.md'),'numpy':np.__version__,'native_manager_forwards':0,'base_pretraining_unknown':True}
(D/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt,indent=2))

