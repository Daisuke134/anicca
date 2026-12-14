import csv,io,zipfile,pathlib,hashlib,json,sys,itertools,numpy as np
D=pathlib.Path(__file__).resolve().parent
ZP=D.parent/'igt-matched-20261214'/'source.zip'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,x):p.write_text(json.dumps(x,sort_keys=True,indent=2)+'\n')
if sha(ZP)!='f1d2329fd881628d89d8d4bf1ead649f3590470fe8a5338f1e2b38a38f1ccebf':raise ValueError('source')
trainnames=['Fridberg','Horstmann','SteingroverInPrep','Maia','Worthy','Kjome']; valnames=['Premkumar','Wetzels']
def source(names):
 out=[]
 with zipfile.ZipFile(ZP) as z:
  for n in (95,100,150):
   def rows(k):return list(csv.reader(io.StringIO(z.read(f'IGTdataSteingroever2014/{k}_{n}.csv').decode())))[1:]
   for idx,c,w,l in zip(*(rows(k) for k in ['index','choice','wi','lo'])):
    if idx[1] not in names:continue
    if not c[0]==w[0]==l[0]:raise ValueError('source alignment')
    y=np.array(c[1:91],int)-1;g=np.array(w[1:91],float);loss=np.array(l[1:91],float)
    if np.any(g<0) or np.any(loss>0):raise ValueError('source sign')
    out.append((y,(g+loss)/100))
 return np.stack([x[0] for x in out]),np.stack([x[1] for x in out])
grid=np.array(list(itertools.product([.1,.3,.7],[.5,1.,1.5],[.5,1.,2.],[.5,2.,5.])))
def soft(x):
 e=np.exp(x-x.max(-1,keepdims=True));return e/e.sum(-1,keepdims=True)
def gridpred(y,r):
 N,T=y.shape; K=len(grid);q=np.zeros((N,K,4));p=np.empty((N,T,K,4));a,alpha,lam,beta=grid.T
 for t in range(T):
  p[:,t]=soft(q*beta[None,:,None])
  u=np.where(r[:,t,None]>=0,1,-lam[None,:])*abs(r[:,t,None])**alpha[None,:]
  ii=np.arange(N)[:,None];jj=np.arange(K)[None,:];aa=y[:,t,None]
  q[ii,jj,aa]+=a[None,:]*(u-q[ii,jj,aa])
 return p
def obs(p,y):return np.take_along_axis(p,y[:,:,None,None],axis=-1)[...,0]
def adaptive(p,y,w):
 N,T,K,_=p.shape;w=np.broadcast_to(w,(N,K)).copy();out=np.empty((N,T,4));o=obs(p,y)
 for t in range(T):
  out[:,t]=np.einsum('nk,nkc->nc',w,p[:,t])
  w*=o[:,t];w/=w.sum(1,keepdims=True)
 return out
def stat(y,r,prior,m):
 N,T=y.shape;h=np.zeros((N,4));tr=np.zeros((N,4,4));v=np.zeros((N,4));p=np.zeros((N,T,4));ev=p.copy();pers=p.copy()
 for t in range(T):
  ev[:,t]=soft(2*v/np.maximum(h,1));pers[:,t]=prior if t==0 else .1+.6*np.eye(4)[y[:,t-1]]
  if t:
   row=tr[np.arange(N),y[:,t-1]]
   p[:,t]=(row+4*m[y[:,t-1]])/(row.sum(1,keepdims=True)+4)
  else:p[:,t]=prior
  if t:tr[np.arange(N),y[:,t-1],y[:,t]]+=1
  h[np.arange(N),y[:,t]]+=1;v[np.arange(N),y[:,t]]+=r[:,t]
 return {'uniform':np.full_like(p,.25),'population':np.broadcast_to(prior,p.shape),'persistence':pers,'personal_markov':p,'ev':ev}
def predict(y,r,w):
 p=gridpred(y,r);out=stat(y,r,np.array(w['prior']),np.array(w['markov']))
 out['rw']=p[:,:,w['rw_index']];out['pvl']=p[:,:,w['pvl_index']]
 out['adaptive_pvl']=adaptive(p,y,np.array(w['mixture']))
 for a in [0,.25,.5,.75,1]:out[f'hybrid_{a}']=(1-a)*out['personal_markov']+a*out['adaptive_pvl']
 return {k:v[:,20:90] for k,v in out.items()}
def loss(p,y):return -np.log(np.maximum(np.take_along_axis(p,y[...,None],axis=-1)[...,0],1e-300))
def metric(p,y):
 c=p.max(-1);ok=p.argmax(-1)==y;b=np.minimum((10*c).astype(int),9)
 return {'nll':float(loss(p,y).mean()),'brier':float(((p-np.eye(4)[y])**2).sum(-1).mean()),'accuracy':float(ok.mean()),'ece':float(sum(abs(c[b==i].sum()-ok[b==i].sum()) for i in range(10))/y.size)}
def train():
 y,r=source(trainnames);pv=gridpred(y,r);L=np.log(np.maximum(obs(pv,y),1e-300)).sum(1);ids=np.flatnonzero((grid[:,1]==1)&(grid[:,2]==1));rw=int(ids[np.argmax(L[:,ids].sum(0))]);best=int(np.argmax(L.sum(0)))
 mix=np.ones(len(grid))/len(grid)
 for _ in range(30):
  post=soft(L+np.log(mix));mix=(post.sum(0)+1)/(len(y)+len(grid))
 old=json.loads((D.parent/'igt-matched-20261214'/'weights.json').read_text())
 w=dict(prior=old['prior'],markov=old['markov'],rw_index=rw,pvl_index=best,mixture=mix.tolist(),grid=grid.tolist(),source_weights_sha=sha(D.parent/'igt-matched-20261214'/'weights.json'))
 vy,vr=source(valnames);pred=predict(vy,vr,w);vm={k:metric(p,vy[:,20:]) for k,p in pred.items()};w['selected']=min(vm,key=lambda k:(vm[k]['nll'],k));save(D/'weights.json',w)
 save(D/'validation.json',dict(train=len(y),validation=len(vy),metrics=vm,selected=w['selected'],weights_sha=sha(D/'weights.json'),rw=grid[rw].tolist(),pvl=grid[best].tolist(),grid_count=len(grid),em_iterations=30,numpy=np.__version__,python=sys.version))
 print((D/'validation.json').read_text())
if __name__=='__main__':train()
