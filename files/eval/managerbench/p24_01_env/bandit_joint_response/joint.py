import pathlib,sys,json,hashlib,time,math
import numpy as np
import mlx.core as mx,mlx.nn as nn,mlx.optimizers as opt
D=pathlib.Path(__file__).resolve().parent
P=D.parent/'bandit-missing-aware-20261215'
sys.path.insert(0,str(P))
import experiment as E
sha=E.sha; req=E.req
def save(n,x): (D/n).write_text(json.dumps(x,indent=2,sort_keys=True)+'\n')
def sig(x): return 1/(1+np.exp(-np.clip(x,-35,35)))
def logit(x): return np.log(x)-np.log1p(-x)
def response_features(v,r,q,p0):
 n,t=v.shape; count=np.zeros(n);gap=np.zeros(n);last=np.zeros(n);last_r=np.zeros(n);xs=[];bs=[]
 for j in range(t):
  beta=(count+20*p0)/(j+20)
  recent=v[:,max(0,j-5):j].sum(1)/max(1,min(j,5))
  entropy=-(q[:,j-20]*np.log(q[:,j-20])).sum(-1) if j>=20 else np.full(n,np.log(4))
  xs.append(np.stack([beta,recent,last,np.minimum(gap/10,1),last_r,np.full(n,j/90),entropy/np.log(4)],-1))
  bs.append(beta)
  count+=v[:,j];gap=np.where(v[:,j],0,gap+1);last=v[:,j].astype(float);last_r=np.where(v[:,j],r[:,j],last_r)
 return np.stack(xs,1),np.stack(bs,1)
class Net(nn.Module):
 def __init__(self):super().__init__();self.gru=nn.GRU(7,8);self.head=nn.Linear(8,1)
 def __call__(self,x,b):return self.head(self.gru(x)).squeeze(-1)+b
def gp(m,x,b):
 a=[]
 for i in range(0,len(x),128):
  z=mx.sigmoid(m(mx.array(x[i:i+128],dtype=mx.float32),mx.array(logit(b[i:i+128]),dtype=mx.float32)));mx.eval(z);a.append(np.array(z,dtype=float))
 return np.clip(np.concatenate(a),1e-7,1-1e-7)
def binary(p,v):
 return -(v*np.log(p)+(~v)*np.log1p(-p))
def temp(q,t):
 z=q**(1/t);return z/z.sum(-1,keepdims=True)
def ece(p,y):
 ids=np.minimum((p*10).astype(int),9)
 return float(sum(abs(p[ids==i].sum()-y[ids==i].sum()) for i in range(10))/len(y))
def score(p,q,y,v):
 j=np.concatenate([1-p[...,None],p[...,None]*q],-1);k=np.where(v,y+1,0)
 loss=-np.log(np.take_along_axis(j,k[...,None],-1)[...,0]);bl=binary(p,v);cl=-np.log(np.take_along_axis(q,y[...,None],-1)[...,0])
 req(np.max(abs(loss-bl-v*cl))<1e-10,'chain')
 req(np.max(abs(j.sum(-1)-1))<1e-10,'simplex')
 one=np.eye(5)[k];pred=j.argmax(-1)
 return dict(joint_nll=float(loss.mean()),joint_brier=float(((j-one)**2).sum(-1).mean()),joint_accuracy=float((pred==k).mean()),joint_ece=ece(j.max(-1).ravel(),(pred==k).ravel()),response_nll=float(bl.mean()),response_brier=float(((p-v)**2).mean()),response_ece=ece(p.ravel(),v.ravel()),choice_nll=float(cl[v].mean()),chain_error=float(np.max(abs(loss-bl-v*cl)))),loss
def main():
 start=time.monotonic(); prev=json.loads((P/'training.json').read_text());req(sha(P/'mask_gap_gru.safetensors')==prev['weights_sha'],'previous weights');old=E.Net();old.load_weights(str(P/'mask_gap_gru.safetensors'))
 y,r,v,sg,types=E.target();allq=E.evaluate(y,r,v,old);q=allq['mask_gap_gru'];mark=allq['markov'];req(np.array_equal(np.unique(sg),[2,3,4]),'schedule')
 dev=np.flatnonzero(sg!=4);test=np.flatnonzero(sg==4);rank=sorted(dev,key=lambda i:hashlib.sha256(f'joint1515:{i}'.encode()).hexdigest());nv=len(rank)//5;va=np.array(rank[:nv]);tr=np.array(rank[nv:]);req(not(set(tr)&set(va) or set(tr)&set(test) or set(va)&set(test)),'split')
 p0=float((v[tr].sum()+1)/(v[tr].size+2));x,b=response_features(v,r,q,p0);xt=x[tr,20:];yt=v[tr,20:].astype(float);bt=b[tr,20:]
 w=np.zeros(8);xx=np.concatenate([np.ones((*x.shape[:2],1)),x],-1);tx=xx[tr,20:]
 for i in range(400):
  z=sig(logit(bt)+tx@w);grad=np.mean((z-yt)[...,None]*tx,axis=(0,1))+.001*w;w-=.3*grad
 mx.random.seed(1515);model=Net();o=opt.Adam(.003);rng=np.random.default_rng(1515)
 def loss(m,a,c,z):
  out=m(a,c)[:,20:];return (mx.maximum(out,0)-out*z+mx.log1p(mx.exp(-mx.abs(out)))).mean()
 vg=nn.value_and_grad(model,loss);updates=0
 for ep in range(10):
  perm=rng.permutation(tr)
  for i in range(0,len(perm),128):
   ii=perm[i:i+128];l,g=vg(model,mx.array(x[ii],dtype=mx.float32),mx.array(logit(b[ii]),dtype=mx.float32),mx.array(v[ii,20:],dtype=mx.float32));o.update(model,g);mx.eval(model.parameters(),o.state,l);updates+=1
 model.save_weights(str(D/'response_gru.safetensors'));pred={'constant':np.full_like(b,p0),'beta':b,'logistic':sig(logit(b)+xx@w),'gru':gp(model,x,b)}
 scoresv={k:float(binary(p[va,20:],v[va,20:]).mean()) for k,p in pred.items()};selected=min(scoresv,key=scoresv.get);temps=[.7,.8,.9,1,1.1,1.2,1.4];tv={str(t):score(pred[selected][va,20:],temp(q[va],t),y[va,20:],v[va,20:])[0]['choice_nll'] for t in temps};T=min(temps,key=lambda t:tv[str(t)])
 save('weights.json',dict(p0=p0,logistic=w.tolist(),selected=selected,temperature=T,gru_sha=sha(D/'response_gru.safetensors'),protocol_sha=sha(D/'protocol.md'),split_sha=hashlib.sha256(json.dumps([tr.tolist(),va.tolist(),test.tolist()]).encode()).hexdigest()))
 # separate reload before held-schedule scoring
 wf=json.loads((D/'weights.json').read_text());m2=Net();req(wf['gru_sha']==sha(D/'response_gru.safetensors'),'hash');m2.load_weights(str(D/'response_gru.safetensors'));re=float(np.max(abs(gp(m2,x,b)-pred['gru'])));req(re<1e-6,'reload')
 a=y[test,20:];vv=v[test,20:];out={};losses={}
 for name,p in pred.items():out[name],losses[name]=score(p[test,20:],q[test],a,vv)
 out['selected_calibrated'],losses['selected_calibrated']=score(pred[selected][test,20:],temp(q[test],T),a,vv)
 out['beta_markov'],losses['beta_markov']=score(b[test,20:],mark[test],a,vv)
 # independent scalar joint score from factors (no individual outputs persisted)
 pp=pred[selected][test,20:];qq=temp(q[test],T);z=math.fsum(-math.log(float(pp[i,j])*float(qq[i,j,a[i,j]])) if vv[i,j] else -math.log1p(-float(pp[i,j])) for i in range(len(test)) for j in range(70))/vv.size
 err=abs(z-out['selected_calibrated']['joint_nll']);req(err<1e-10,'scalar')
 # prefix mutation includes future mask, rewards and choices; compare through trial 45
 yy=y[:8].copy();rr=r[:8].copy();vm=v[:8].copy();yy[:,45:]=(yy[:,45:]+1)%4;rr[:,45:]=1-rr[:,45:];vm[:,45:]=~vm[:,45:]
 qq2=E.evaluate(yy,rr,vm,old)['mask_gap_gru'];x2,b2=response_features(vm,rr,qq2,p0);pre=max(float(np.max(abs(x2[:,:46]-x[:8,:46]))),float(np.max(abs(gp(m2,x2,b2)[:,:46]-pred['gru'][:8,:46]))));req(pre<1e-6,'future')
 boot={};ix=np.random.default_rng(1515).integers(len(test),size=(2000,len(test)))
 for k in ['constant','beta','logistic','gru','beta_markov']:
  d=(losses['selected_calibrated']-losses[k]).mean(1);boot[k]=[float(d.mean()),*np.quantile(d[ix].mean(1),[.025,.975]).tolist()]
 save('receipt.json',dict(status='PARTIAL_DEVELOPMENT_NO_PROMOTION',people=[len(tr),len(va),len(test)],trials=[int(len(i)*70) for i in [tr,va,test]],response_counts=[int(v[i,20:].sum()) for i in [tr,va,test]],p0=p0,selected=selected,temperature=T,val_response_nll=scoresv,val_choice_nll=tv,scores=out,contrasts=boot,scalar_error=err,prefix_error=pre,reload_error=re,params=sum(int(a.size) for _,a in nn.utils.tree_flatten(model.parameters())) if hasattr(nn,'utils') and hasattr(nn.utils,'tree_flatten') else None,updates=updates,logistic_updates=400,device=str(mx.default_device()),seconds=time.monotonic()-start,source_sha=sha(E.P/'external.csv'),code_sha=sha(D/'joint.py'),weights_sha=sha(D/'weights.json')))
 print((D/'receipt.json').read_text())
if __name__=='__main__':main()
