import csv,io,zipfile,hashlib,json,pathlib,sys,time
import numpy as np
D=pathlib.Path(__file__).parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def require(x,msg):
 if not x:raise ValueError(msg)
def softmax(z):
 e=np.exp(z-z.max(axis=1,keepdims=True));return e/e.sum(axis=1,keepdims=True)
def one(y):return np.eye(5)[y-1]
def metrics(p,y):
 a=np.broadcast_to(p[:,None,:],(*y.shape,5)); o=one(y)
 conf=a.max(-1); ok=(a.argmax(-1)+1)==y
 ece=sum(abs(ok[m].mean()-conf[m].mean())*m.mean() for k in range(10) if (m:=(conf>=k/10)&(conf<(k+1)/10 if k<9 else conf<=1)).any())
 return dict(nll=float(-np.log((a*o).sum(-1)).mean()),brier=float(((a-o)**2).sum(-1).mean()),accuracy=float(ok.mean()),ece=float(ece),rps=float(((a.cumsum(-1)[...,:-1]-o.cumsum(-1)[...,:-1])**2).sum(-1).mean()))
with zipfile.ZipFile(D/'data.zip') as z:
 raw=z.read('turkiye-student-evaluation_generic.csv')
rows=list(csv.DictReader(io.StringIO(raw.decode())))
C=np.array([int(r['class']) for r in rows]); Y=np.array([[int(r[f'Q{i}']) for i in range(1,29)] for r in rows])
require(Y.shape==(5820,28) and np.isin(Y,np.arange(1,6)).all(),'data shape/range')
require(set(C)==set(range(1,14)),'course codes')
parts=[np.flatnonzero(C<=8),np.flatnonzero((C>=9)&(C<=10)),np.flatnonzero(C>=11)]
tr,va,te=parts
require(len(set(tr)&set(te))==0,'row overlap')
H=Y[:,:8]; Q=[np.arange(8,20),np.arange(20,24),np.arange(24,28)]
T=Y[tr][:,Q[0]]
prior=(one(T).sum((0,1))+1)/(T.size+5)
mean=H[tr].mean(0); sd=H[tr].std(0); require((sd>0).all(),'support constant')
_,_,V=np.linalg.svd((H[tr]-mean)/sd,full_matrices=False)
P=V[:2].T
# Deterministic sign convention, independent of test.
for j in range(2):
 if P[np.argmax(np.abs(P[:,j])),j]<0:P[:,j]*=-1
def feat(h,kind):
 hist=one(h).mean(1); lat=((h-mean)/sd)@P
 x={'hist':hist,'latent':lat,'both':np.c_[hist,lat]}[kind]
 return np.c_[np.ones(len(h)),x]
weights={}
for k in ['hist','latent','both']:
 X=feat(H[tr],k); target=one(T).mean(1); W=np.zeros((X.shape[1],5))
 for _ in range(600):
  grad=X.T@(softmax(X@W)-target)/len(X);grad[1:]+=.01*W[1:];W-=.1*grad
 weights[k]=W.tolist()
w={'prior':prior.tolist(),'mean':mean.tolist(),'sd':sd.tolist(),'pca':P.tolist(),'models':weights}
(D/'weights.json').write_text(json.dumps(w,sort_keys=True,separators=(',',':'))+'\n')
w=json.loads((D/'weights.json').read_text()); require(np.array_equal(P,np.array(w['pca'])),'reload')
def preds(h):
 out={'uniform':np.full((len(h),5),.2),'population':np.broadcast_to(prior,(len(h),5)), 'personal':(one(h).sum(1)+4*prior)/12}
 for k,W in w['models'].items():out[k]=softmax(feat(h,k)@np.array(W))
 for p in out.values():require(np.isfinite(p).all() and np.allclose(p.sum(1),1),'invalid probabilities')
 return out
pv=preds(H[va]); val={k:metrics(p,Y[va][:,Q[1]]) for k,p in pv.items()}
selected=min(val,key=lambda k:val[k]['nll'])
# Write selection before scoring test.
(D/'selection.json').write_text(json.dumps({'selected':selected,'validation':val},sort_keys=True)+'\n')
pt=preds(H[te]); yt=Y[te][:,Q[2]]; test={k:metrics(p,yt) for k,p in pt.items()}
donor=H[te].copy()
for c in np.unique(C[te]):
 idx=np.flatnonzero(C[te]==c);donor[idx]=H[te][np.roll(idx,1)]
pd=preds(donor)
def losses(p,y):return -np.log((p[:,None,:]*one(y)).sum(-1))
rng=np.random.default_rng(20261214)
contrasts={}
for key,a,b in [('personal-own-donor',pt['personal'],pd['personal']),('latent-own-donor',pt['latent'],pd['latent']),('both-own-donor',pt['both'],pd['both']),('selected-personal',pt[selected],pt['personal']),('latent-personal',pt['latent'],pt['personal']),('both-hist',pt['both'],pt['hist'])]:
 d=losses(a,yt)-losses(b,yt); boot=[]
 for _ in range(2000):
  r=rng.integers(len(yt),size=len(yt));q=rng.integers(yt.shape[1],size=yt.shape[1]);boot.append(d[r][:,q].mean())
 contrasts[key]={'delta':float(d.mean()),'ci':np.quantile(boot,[.025,.975]).tolist()}
trainvec={tuple(v) for v in Y[tr]}; overlap=np.array([tuple(v) in trainvec for v in Y[te]])
sensitivity={k:metrics(p[~overlap],yt[~overlap]) for k,p in pt.items()} if (~overlap).any() else {}
course={str(c):{k:metrics(p[C[te]==c],yt[C[te]==c]) for k,p in pt.items()} for c in np.unique(C[te])}
# Independently scalar-score NLL and multiclass Brier from reloaded predictions.
import math
errs=[]
for k,p in pt.items():
 l=[];b=[]
 for pp,yy in zip(p,yt):
  for y in yy:
   l.append(-math.log(float(pp[y-1])));b.append(sum((float(x)-(j==y-1))**2 for j,x in enumerate(pp)))
 errs += [abs(math.fsum(l)/len(l)-test[k]['nll']),abs(math.fsum(b)/len(b)-test[k]['brier'])]
require(max(errs)<1e-12,'scalar mismatch')
result={'source':'https://doi.org/10.24432/C5S02S','archive_sha256':sha(D/'data.zip'),'csv_sha256':hashlib.sha256(raw).hexdigest(),'protocol_sha256':sha(D/'protocol.md'),'code_sha256':sha(D/'ordinal.py'),'weights_sha256':sha(D/'weights.json'),'numpy':np.__version__,'python':sys.version.split()[0],'rows':len(rows),'split_rows':list(map(len,parts)),'split_targets':[len(p)*len(q) for p,q in zip(parts,Q)],'selected':selected,'val':val,'test':test,'donor':{k:metrics(p,yt) for k,p in pd.items()},'contrasts':contrasts,'course':course,'exact_full_vector_overlap_test_rows':int(overlap.sum()),'sensitivity':sensitivity,'scalar_checks':len(errs),'max_error':max(errs),'updates':1800,'manager_forwards':0,'status':'PARTIAL_DEVELOPMENT_ONLY'}
(D/'receipt.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
print(json.dumps({k:result[k] for k in ['split_rows','split_targets','selected','val','test','contrasts','exact_full_vector_overlap_test_rows','scalar_checks','max_error','weights_sha256']},indent=2))
