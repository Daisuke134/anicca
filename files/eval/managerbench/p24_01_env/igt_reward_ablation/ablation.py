import pathlib,sys,json,hashlib,time,math,numpy as np
HERE=pathlib.Path(__file__).resolve().parent
OLD=HERE.parent/'igt-reward-20261214'
sys.path.insert(0,str(OLD))
import reward as R
import evaluate as E
sha=R.sha
save=R.save
OLD_SHA='ad1ae22d78580b254d1468712c1ce1e08dd7d1c77f35db23de569d1d74633f04'
if sha(OLD/'weights.json')!=OLD_SHA: raise ValueError('previous weights')
wold=json.loads((OLD/'weights.json').read_text())
def prior_features(y,r,mode,mix):
 r=r if mode=='reward' else np.ones_like(r)
 pp=R.gridpred(y,r)
 a=R.adaptive(pp,y,np.array(mix))
 m=R.stat(y,r,np.array(wold['prior']),np.array(wold['markov']))['personal_markov']
 p=.75*m+.25*a
 n,t=y.shape
 freq=np.zeros((n,t,4)); recent=freq.copy(); last=freq.copy(); rr=freq.copy()
 count=np.zeros((n,4)); sums=count.copy(); eye=np.eye(4)
 for j in range(t):
  freq[:,j]=(count+1)/(j+4)
  if j:
   last[:,j]=eye[y[:,j-1]]
   recent[:,j]=eye[y[:,max(0,j-5):j]].mean(1)
  rr[:,j]=np.tanh(sums/np.maximum(count,1))
  count+=eye[y[:,j]]
  sums+=eye[y[:,j]]*r[:,j,None]
 x=np.stack([np.log(p),np.log(m),np.log(a),freq,recent,last,rr,np.broadcast_to(np.arange(t)[None,:,None]/90,p.shape)],-1)
 return p[:,20:],x[:,20:],m[:,20:],a[:,20:]
def fit_mixture(y,r):
 pp=R.gridpred(y,r); L=np.log(np.maximum(R.obs(pp,y),1e-300)).sum(1)
 mix=np.ones(len(R.grid))/len(R.grid)
 for _ in range(30):
  post=R.soft(L+np.log(mix));mix=(post.sum(0)+1)/(len(y)+len(R.grid))
 return mix.tolist()
def output(p,x,params,kind):
 if kind=='linear': z=np.einsum('...d,d->...',x,params[0])
 elif kind=='mlp': z=np.tanh(x@params[0]+params[1])@params[2]
 elif kind=='intercept': z=params[0]
 else: raise ValueError(kind)
 return R.soft(np.log(p)+z)
def train_head(p,x,y,kind):
 x=x.reshape(-1,4,x.shape[-1]);p=p.reshape(-1,4); y=y.ravel();target=np.eye(4)[y]
 rng=np.random.default_rng(1412)
 if kind=='linear': params=[np.zeros(x.shape[-1])]
 elif kind=='mlp': params=[rng.normal(0,.15,(x.shape[-1],8)),np.zeros(8),np.zeros(8)]
 else: params=[np.zeros(4)]
 lr=.02; steps=150
 for i in range(steps):
  pr=output(p,x,params,kind); e=(pr-target)/len(y)
  if kind=='linear': grad=[np.einsum('nc,ncd->d',e,x)]
  elif kind=='intercept': grad=[e.sum(0)]
  else:
   h=np.tanh(x@params[0]+params[1]);dh=e[...,None]*params[2]*(1-h*h)
   grad=[np.einsum('ncd,nch->dh',x,dh),dh.sum((0,1)),np.einsum('nc,nch->h',e,h)]
  params=[a-lr*(g+.001*a) for a,g in zip(params,grad)]
 return [a.tolist() for a in params]
def preds(y,r,w):
 out={}
 for mode in ('reward','constant'):
  p,x,m,a=prior_features(y,r,mode,w['mixtures'][mode])
  out['markov']=m
  out[mode+'_adaptive']=a;out[mode+'_hybrid']=p
  for kind in ('intercept','linear','mlp'):
   out[mode+'_'+kind]=output(p,x,[np.array(v) for v in w['heads'][mode][kind]],kind)
  for temp in (.8,1.25,1.5):
   out[mode+'_hybrid_temp_'+str(temp)]=R.soft(np.log(p)/temp)
 return out
def training():
 y,r=R.source(R.trainnames);v,vr=R.source(R.valnames)
 w={'source_sha':sha(R.ZP),'old_weights_sha':OLD_SHA,'mixtures':{},'heads':{},'steps':150,'seed':1412}
 for mode in ('reward','constant'):
  mix=fit_mixture(y,r if mode=='reward' else np.ones_like(r))
  if mode=='reward' and np.max(np.abs(np.array(mix)-wold['mixture']))>1e-12:raise ValueError('reward mixture mismatch')
  w['mixtures'][mode]=mix
  p,x,_,_=prior_features(y,r,mode,mix)
  w['heads'][mode]={kind:train_head(p,x,y[:,20:],kind) for kind in ('intercept','linear','mlp')}
 out=preds(v,vr,w);metrics={k:R.metric(p,v[:,20:]) for k,p in out.items()}
 w['selected']=min(metrics,key=lambda k:(metrics[k]['nll'],k))
 save(HERE/'weights.json',w);save(HERE/'validation.json',{'metrics':metrics,'selected':w['selected'],'weights_sha':sha(HERE/'weights.json'),'train_people':len(y),'validation_people':len(v),'train_trials':int(y[:,20:].size),'validation_trials':int(v[:,20:].size),'python':sys.version,'numpy':np.__version__})
 print('FROZEN',w['selected'],sha(HERE/'weights.json'),flush=True)
def independent_score(p,y):
 nll=brier=acc=0.; bins=[[0.,0] for _ in range(10)]
 for row,k in zip(p.reshape(-1,4).tolist(),y.ravel().tolist()):
  if not math.isclose(sum(row),1,abs_tol=1e-10): raise ValueError('sum')
  nll-=math.log(row[k]);brier+=sum((v-(j==k))**2 for j,v in enumerate(row))
  j=max(range(4),key=lambda j:row[j]);acc+=j==k;bins[min(9,int(row[j]*10))][0]+=row[j]-(j==k)
 n=y.size
 return dict(nll=nll/n,brier=brier/n,accuracy=acc/n,ece=sum(abs(a) for a,_ in bins)/n)
def evaluation():
 val=json.loads((HERE/'validation.json').read_text());w=json.loads((HERE/'weights.json').read_text())
 if sha(HERE/'weights.json')!=val['weights_sha']:raise ValueError('weights')
 y,r,_=E.external();out=preds(y,r,w); yy=y[:,20:]
 metrics={k:R.metric(p,yy) for k,p in out.items()}
 audit=max(abs(m[k]-independent_score(out[name],yy)[k]) for name,m in metrics.items() for k in m)
 if audit>1e-10:raise ValueError('metric mismatch')
 # Causality: changing outcome at t must not change prediction at t or before.
 altered=r.copy();altered[:,45:]*=-1
 changed=preds(y,altered,w)
 prefix=max(float(np.max(np.abs(p[:,:26]-changed[k][:,:26]))) for k,p in out.items())
 if prefix>1e-12:raise ValueError('future leakage')
 # Check actual no-reward path is invariant to arbitrary rewards.
 no_reward=max(float(np.max(np.abs(p-changed[k]))) for k,p in out.items() if k.startswith('constant'))
 if no_reward>1e-12:raise ValueError('constant control')
 rng=np.random.default_rng(1412);ix=rng.integers(len(y),size=(2000,len(y)))
 pairs=[('reward_hybrid','constant_hybrid'),('reward_hybrid','markov'),('reward_mlp','reward_linear'),('reward_mlp','reward_intercept'),('reward_mlp','constant_mlp'),('reward_mlp','reward_hybrid'),(w['selected'],'markov')]
 contrasts={}
 for a,b in pairs:
  d=(R.loss(out[a],yy)-R.loss(out[b],yy)).mean(1)
  contrasts[a+' minus '+b]=[float(d.mean()),*np.quantile(d[ix].mean(1),[.025,.975]).tolist()]
 save(HERE/'receipt.json',dict(status='PARTIAL_DEVELOPMENT_ONLY_NO_PROMOTION',validation=val,metrics=metrics,contrasts=contrasts,n=len(y),trials=int(yy.size),source_sha=sha(R.ZP),previous_weights_sha=OLD_SHA,external_manifest_sha=sha(OLD/'external-manifest.json'),external_doi='10.17632/2pw2m39yct.2',metric_audit_max=audit,metric_audit_count=len(metrics)*4,prefix_reward_mutation_error=prefix,no_reward_mutation_error=no_reward,head_updates=900,mixture_em_updates=60,selected=w['selected'],native_manager_new_forwards=0))
 print((HERE/'receipt.json').read_text())
if __name__=='__main__':
 if sys.argv[1]=='train':training()
 elif sys.argv[1]=='eval':evaluation()
 else:raise ValueError('mode')
