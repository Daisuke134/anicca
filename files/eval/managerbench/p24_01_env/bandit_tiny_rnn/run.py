import pathlib,sys,json,hashlib,csv,time,ast
import numpy as np
import mlx.core as mx,mlx.nn as nn,mlx.optimizers as opt
D=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'igt-reward-ablation-20261214'))
import ablation as A
R=A.R
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def req(b,msg):
 if not b:raise ValueError(msg)
def save(p,x):R.save(D/p,x)
P=D.parent/'igt-bandit-transfer-20261215'
# Reuse exact parser without importing its top-level model execution.
tree=ast.parse((P/'transfer.py').read_text());f=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='external')
g={'D':P,'sha':sha,'req':req,'csv':csv,'np':np}
exec(compile(ast.Module(body=[f],type_ignores=[]),'source_parser','exec'),g)
W=D.parent/'igt-reward-ablation-20261214'/'weights.json'
req(sha(W)=='09789ff8cd785aeb207edbb934eeebd2d98e85de36b68f2a983f08612f298a5d','prior hash')
w=json.loads(W.read_text())
def features(y,r):
 out={}
 for mode in ('reward','constant'):
  pp=[];xx=[];mm=[]
  for a in range(0,len(y),32):
   p,x,m,_=A.prior_features(y[a:a+32],r[a:a+32],mode,w['mixtures'][mode]);pp.append(p);xx.append(x);mm.append(m)
  p=np.concatenate(pp);x=np.concatenate(xx);m=np.concatenate(mm)
  out[mode]=(p,x,A.output(p,x,[np.array(v) for v in w['heads'][mode]['linear']],'linear'))
 out['markov']=m
 return out
def inputs(y,r,mode):
 eye=np.eye(4,dtype=np.float32)[y];z=np.zeros((*y.shape,4,2),np.float32)
 z[:,1:,:,0]=eye[:,:-1]
 z[:,1:,:,1]=eye[:,:-1]*(r[:,:-1,None] if mode=='reward' else 1.)
 return z
class Net(nn.Module):
 def __init__(self):
  super().__init__();self.gru=nn.GRU(2,8);self.head=nn.Linear(8,1)
 def __call__(self,x,prior):
  n,t,k,d=x.shape
  h=self.gru(x.transpose(0,2,1,3).reshape(n*k,t,d))
  z=self.head(h).reshape(n,k,t).transpose(0,2,1)[:,20:]
  return z+prior
def prob(model,x,p):
 a=[]
 for i in range(0,len(x),128):
  q=mx.softmax(model(mx.array(x[i:i+128]),mx.array(p[i:i+128],dtype=mx.float32)),axis=-1);mx.eval(q);a.append(np.array(q,dtype=np.float64))
 q=np.concatenate(a);return q/q.sum(-1,keepdims=True)
def offset(f,mode,kind):return np.log(f[mode][2]) if kind=='residual' else np.zeros_like(f[mode][2])
def base(f):
 return {'markov':f['markov'],'frozen_reward_linear':f['reward'][2],'frozen_constant_linear':f['constant'][2]}
def train():
 t=time.monotonic();y,r,ids,_=g['external']();req(len(y)==698,'source count')
 rank=sorted(range(len(y)),key=lambda i:hashlib.sha256(f'bandit-dev-1512:{ids[i]}'.encode()).hexdigest())
 vi=np.array(rank[:140]);ti=np.array(rank[140:]);req(not set(ti)&set(vi),'split')
 yt,rt=y[ti],r[ti];yv,rv=y[vi],r[vi]
 ft,fv=features(yt,rt),features(yv,rv);out=base(fv);heads={};updates=0
 for mode in ('reward','constant'):
  h=A.train_head(ft[mode][0],ft[mode][1],yt[:,20:],'linear');heads[mode]=h
  out['refit_'+mode]=A.output(fv[mode][0],fv[mode][1],[np.array(v) for v in h],'linear')
  for kind in ('direct','residual'):
   name=mode+'_'+kind;mx.random.seed(1512);model=Net();optimizer=opt.Adam(.003)
   x=inputs(yt,rt,mode);p=offset(ft,mode,kind);vy=mx.array(yt[:,20:]);rng=np.random.default_rng(1512)
   def loss(m,a,b,c):return nn.losses.cross_entropy(m(a,b),c,reduction='mean')
   vg=nn.value_and_grad(model,loss)
   for epoch in range(3):
    perm=rng.permutation(len(yt))
    for start in range(0,len(yt),128):
     ix=perm[start:start+128];l,grad=vg(model,mx.array(x[ix]),mx.array(p[ix],dtype=mx.float32),vy[mx.array(ix,dtype=mx.int32)]);optimizer.update(model,grad);mx.eval(model.parameters(),optimizer.state,l);updates+=1
   model.save_weights(str(D/(name+'.safetensors')))
   out[name]=prob(model,inputs(yv,rv,mode),offset(fv,mode,kind))
   print(name,'val',R.metric(out[name],yv[:,20:]),flush=True)
 scores={k:R.metric(q,yv[:,20:]) for k,q in out.items()}
 selected=min(scores,key=lambda k:(scores[k]['nll'],k))
 save('heads.json',heads)
 hashes={p.name:sha(p) for p in D.glob('*.safetensors')}
 hashes['heads.json']=sha(D/'heads.json')
 save('training.json',dict(selected=selected,scores=scores,hashes=hashes,train=len(ti),validation=len(vi),updates=updates,linear_updates=300,seconds=time.monotonic()-t,protocol_sha=sha(D/'protocol.md'),source_sha=sha(P/'external.csv'),split_sha=hashlib.sha256(json.dumps([ti.tolist(),vi.tolist()]).encode()).hexdigest(),device=str(mx.default_device())))
 print('FROZEN',selected,hashes,flush=True)
if __name__=='__main__':train()
