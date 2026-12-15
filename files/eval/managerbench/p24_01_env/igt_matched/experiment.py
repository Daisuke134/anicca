import numpy as np, json, csv, io, zipfile, hashlib, pathlib, collections, sys
D=pathlib.Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
if sha(D/'source.zip')!='f1d2329fd881628d89d8d4bf1ead649f3590470fe8a5338f1e2b38a38f1ccebf':raise ValueError('source hash')
groups=[['Fridberg','Horstmann','SteingroverInPrep','Maia','Worthy','Kjome'],['Premkumar','Wetzels'],['Wood','Steingroever2011']]
Z=zipfile.ZipFile(D/'source.zip')
def rows(k,n):
 return list(csv.reader(io.StringIO(Z.read(f'IGTdataSteingroever2014/{k}_{n}.csv').decode())))[1:]
def load(g):
 out=[]
 for n in [95,100,150]:
  idx=rows('index',n); cs=rows('choice',n)
  if len(idx)!=len(cs):raise ValueError('alignment')
  for i,(ix,c) in enumerate(zip(idx,cs)):
   if ix[1] in groups[g]:
    a=np.array([int(v) for v in c[1:91]])-1
    if len(a)!=90 or np.any((a<0)|(a>3)):raise ValueError('choice')
    out.append((ix[1],n,i,a))
 return out
train,val=load(0),load(1)
def feat(a):
 h=np.zeros(4); tr=np.zeros((4,4)); X=[]; C=[]; H=[]; T=[]
 for t in range(1,90):
  h[a[t-1]]+=1
  if t>=2:tr[a[t-2],a[t-1]]+=1
  if t<20:continue
  last=a[t-1]; X.append(np.r_[h/t,np.eye(4)[last],np.bincount(a[t-5:t],minlength=4)/5,t/90]);C.append(last);H.append(h.copy());T.append(tr[last].copy())
 return np.array(X),np.array(C),np.array(H),np.array(T)
def arrays(rs,donor=False):
 if donor:
  ix={s:[i for i,r in enumerate(rs) if r[0]==s] for s in set(r[0] for r in rs)}
  ds={i:ids[(j+1)%len(ids)] for ids in ix.values() for j,i in enumerate(ids)}
 else:ds={i:i for i in range(len(rs))}
 features=[feat(rs[ds[i]][3]) for i in range(len(rs))]
 X,C,H,T=(np.concatenate([f[k] for f in features]) for k in range(4))
 y=np.concatenate([r[3][20:] for r in rs])
 return np.c_[np.ones(len(X)),X],C,H,T,y
A=arrays(train)
prior=(np.bincount(A[-1],minlength=4)+1)/(len(A[-1])+4)
counts=np.zeros((4,4));np.add.at(counts,(A[1],A[-1]),1)
markov=(counts+10*prior)/(counts.sum(1,keepdims=True)+10)
def base(a):
 X,C,H,T,y=a
 return {'uniform':np.full((len(y),4),.25),'population':np.broadcast_to(prior,(len(y),4)), 'persistence':.1+.6*np.eye(4)[C], 'personal':(H+4*prior)/(H.sum(1,keepdims=True)+4), 'markov':markov[C], 'personal_markov':(T+4*markov[C])/(T.sum(1,keepdims=True)+4)}
def soft(z):
 z=z-z.max(1,keepdims=True); e=np.exp(z);return e/e.sum(1,keepdims=True)
def fit(a,cols):
 X=a[0][:,:cols]; y=a[-1]; off=np.log(base(a)['personal_markov']);W=np.zeros((cols,4))
 for _ in range(300):
  p=soft(off+X@W);W-=.2*(X.T@(p-np.eye(4)[y])/len(y)+.01*W)
 return W
W=fit(A,A[0].shape[1]); I=fit(A,1)
def predict(a):
 p=base(a); off=np.log(p['personal_markov']);p['intercept']=soft(off+a[0][:,:1]@I);p['residual']=soft(off+a[0]@W);return p
def losses(p,y):return -np.log(p[np.arange(len(y)),y])
def metric(p,y):
 c=p.max(1);ok=p.argmax(1)==y;bins=np.minimum((c*10).astype(int),9)
 return dict(nll=float(losses(p,y).mean()),brier=float(((p-np.eye(4)[y])**2).sum(1).mean()),accuracy=float(ok.mean()),ece=float(sum(abs(c[bins==b].sum()-ok[bins==b].sum()) for b in range(10))/len(y)))
V=arrays(val);vm={k:metric(p,V[-1]) for k,p in predict(V).items()}; selected=min(vm,key=lambda k:(vm[k]['nll'],k))
def save(p,v):p.write_text(json.dumps(v,sort_keys=True,indent=2)+'\n')
save(D/'weights.json',dict(prior=prior.tolist(),markov=markov.tolist(),W=W.tolist(),I=I.tolist(),selected=selected))
weightsha=sha(D/'weights.json')
test=load(2); B=arrays(test); Q=predict(B); donor=predict(arrays(test,True)); Q['residual_donor']=donor['residual'];Q['personal_markov_donor']=donor['personal_markov']
tm={k:metric(p,B[-1]) for k,p in Q.items()}
by={s:{k:metric(p.reshape(-1,70,4)[[r[0]==s for r in test]].reshape(-1,4),B[-1].reshape(-1,70)[[r[0]==s for r in test]].ravel()) for k,p in Q.items()} for s in groups[2]}
rng=np.random.default_rng(1214); indices=[np.flatnonzero([r[0]==s for r in test]) for s in groups[2]]; draw=np.concatenate([rng.choice(ix,(2000,len(ix)),replace=True) for ix in indices],axis=1)
contr={}
for x,y in [('residual','personal_markov'),('residual','intercept'),('residual','residual_donor'),('personal_markov','personal_markov_donor'),('personal_markov','persistence')]:
 d=(losses(Q[x],B[-1])-losses(Q[y],B[-1])).reshape(-1,70).mean(1);contr[x+'-'+y]=[float(d.mean()),*np.quantile(d[draw].mean(1),[.025,.975]).tolist()]
def dup(a,b):return len({tuple(r[3]) for r in a}&{tuple(r[3]) for r in b})
receipt=dict(source_sha=sha(D/'source.zip'),weights_sha=weightsha,counts=[dict(collections.Counter(r[0] for r in rs)) for rs in [train,val,test]],sizes=[len(rs) for rs in [train,val,test]],trial_counts=[70*len(rs) for rs in [train,val,test]],exact_90_duplicate_patterns=[dup(train,val),dup(train,test),dup(val,test)],val=vm,test=tm,by_study=by,contrasts=contr,selected=selected,updates=600,numpy=np.__version__,python=sys.version)
save(D/'receipt.json',receipt)
print(json.dumps(receipt,indent=2))
