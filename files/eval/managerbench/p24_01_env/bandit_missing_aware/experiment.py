import pathlib,sys,json,csv,hashlib,time
import numpy as np
import mlx.core as mx,mlx.nn as nn,mlx.optimizers as opt
D=pathlib.Path(__file__).resolve().parent; P=D.parent/'bandit-tiny-rnn-20261215';sys.path.insert(0,str(P))
import run as M
A,R=M.A,M.R
sha=M.sha;req=M.req
tr=json.loads((P/'training.json').read_text())
for n,h in tr['hashes'].items():req(sha(P/n)==h,'checkpoint')
req(sha(P/'external.csv')=='ad5acb1d3206d5302e2233f9d7aa3cb2eb1d7eb59fdc2c9090710944daec1f0d','external hash')
def features(y,r,valid):
 N,T=y.shape; K=len(R.grid); q=np.zeros((N,K,4)); w=np.broadcast_to(np.array(M.w['mixtures']['reward']),(N,K)).copy();m=np.array(A.wold['markov']); prior=np.array(A.wold['prior']);counts=np.zeros((N,4)); sums=counts.copy(); transitions=np.zeros((N,4,4));last=np.full(N,-1); eye=np.eye(4);a,alpha,lam,beta=R.grid.T
 ps=[];xs=[];ms=[]
 one=eye[y]*valid[...,None]
 for t in range(T):
  pg=R.soft(q*beta[None,:,None]);pvl=np.einsum('nk,nkc->nc',w,pg)
  row=transitions[np.arange(N),np.maximum(last,0)];pm=(row+4*m[np.maximum(last,0)])/(row.sum(1,keepdims=True)+4);pm=np.where((last>=0)[:,None],pm,prior)
  p=.75*pm+.25*pvl
  recent=one[:,max(0,t-5):t].sum(1)/max(1,min(t,5)); prev=one[:,t-1] if t else np.zeros((N,4));freq=(counts+1)/(counts.sum(1,keepdims=True)+4)
  x=np.stack([np.log(p),np.log(pm),np.log(pvl),freq,recent,prev,np.tanh(sums/np.maximum(counts,1)),np.full_like(p,t/90)],-1)
  ps.append(p);xs.append(x);ms.append(pm)
  i=np.flatnonzero(valid[:,t]);j=y[i,t]; old=last[i];has=old>=0;transitions[i[has],old[has],j[has]]+=1;last[i]=j;counts[i,j]+=1;sums[i,j]+=r[i,t]
  obs=pg[i,:,j];w[i]*=obs;w[i]/=w[i].sum(1,keepdims=True)
  u=np.where(r[i,t,None]>=0,1,-lam[None,:])*abs(r[i,t,None])**alpha[None,:];ii=i[:,None];jj=np.arange(K)[None,:];aa=j[:,None];q[ii,jj,aa]+=a[None,:]*(u-q[ii,jj,aa])
 p,x,m=[np.stack(z,1)[:,20:] for z in (ps,xs,ms)];return p,x,m
def feat(y,r,v):
 results=[features(y[i:i+32],r[i:i+32],v[i:i+32]) for i in range(0,len(y),32)];p,x,m=[np.concatenate([z[j] for z in results]) for j in range(3)];return {'markov':m,'linear':A.output(p,x,[np.array(z) for z in M.w['heads']['reward']['linear']],'linear')}
def inputs(y,r,v,extra=False):
 N,T=y.shape;z=np.zeros((N,T,4,4 if extra else 2),np.float32);one=np.eye(4,dtype=np.float32)[y]*v[...,None];z[:,1:,:,0]=one[:,:-1];z[:,1:,:,1]=one[:,:-1]*r[:,:-1,None]
 if extra:
  gap=np.zeros(N);z[:,1:,:,2]=v[:,:-1,None]
  for t in range(1,T):
   gap=np.where(v[:,t-1],0,gap+1);z[:,t,:,3]=np.minimum(gap[:,None]/10,1)
 return z
class Net(nn.Module):
 def __init__(self):super().__init__();self.gru=nn.GRU(4,8);self.head=nn.Linear(8,1)
 def __call__(self,x,prior):
  n,t,k,d=x.shape;h=self.gru(x.transpose(0,2,1,3).reshape(n*k,t,d));return self.head(h).reshape(n,k,t).transpose(0,2,1)[:,20:]+prior
def evaluate(y,r,v,model):
 f=feat(y,r,v);p=np.log(f['linear']);old=M.Net();old.load_weights(str(P/'reward_residual.safetensors'));return {**f,'frozen_gap_zero':M.prob(old,inputs(y,r,v),p),'mask_gap_gru':M.prob(model,inputs(y,r,v,True),p)}
def score(p,y,v):return R.metric(p[v[:,20:]],y[:,20:][v[:,20:]])
def mask(y,r,seed,p):
 v=np.random.default_rng(seed).random(y.shape)>=p;return np.where(v,y,0),np.where(v,r,0),v
def train():
 y,r,ids,_=M.g['external']();rank=sorted(range(len(y)),key=lambda i:hashlib.sha256(f'bandit-dev-1512:{ids[i]}'.encode()).hexdigest());vi=np.array(rank[:140]);ti=np.array(rank[140:]);yt,rt=y[ti],r[ti];yv,rv=y[vi],r[vi];req(len(ti)==558,'split')
 chk=feat(yt[:8],rt[:8],np.ones_like(yt[:8],bool));prev=M.features(yt[:8],rt[:8]);err=max(np.max(abs(chk['linear']-prev['reward'][2])),np.max(abs(chk['markov']-prev['markov'])));req(err<1e-10,'complete equivalence '+str(err))
 sets=[(yt,rt,np.ones_like(yt,bool)),mask(yt,rt,1513,.2)]; data=[(inputs(a,b,c,True),np.log(feat(a,b,c)['linear']),a[:,20:],c[:,20:]) for a,b,c in sets];mx.random.seed(1513);model=Net();o=opt.Adam(.003);rng=np.random.default_rng(1513)
 def loss(m,x,p,y,v):return (nn.losses.cross_entropy(m(x,p),y,reduction='none')*v).sum()/v.sum()
 vg=nn.value_and_grad(model,loss);updates=0
 for e in range(4):
  x,p,a,v=data[e%2];perm=rng.permutation(len(x))
  for i in range(0,len(x),128):
   ix=perm[i:i+128];l,g=vg(model,mx.array(x[ix]),mx.array(p[ix],dtype=mx.float32),mx.array(a[ix]),mx.array(v[ix],dtype=mx.float32));o.update(model,g);mx.eval(model.parameters(),o.state,l);updates+=1
 model.save_weights(str(D/'mask_gap_gru.safetensors'));out={}
 for name,(a,b,c) in [('clean',(yv,rv,np.ones_like(yv,bool))),('mcar20',mask(yv,rv,2513,.2))]:out[name]={k:score(p,a,c) for k,p in evaluate(a,b,c,model).items()}
 selected=min(out['clean'],key=lambda k:sum(out[j][k]['nll'] for j in out));R.save(D/'training.json',dict(updates=updates,selected=selected,scores=out,weights_sha=sha(D/'mask_gap_gru.safetensors'),complete_equivalence=float(err),protocol_sha=sha(D/'protocol.md'),device=str(mx.default_device()),train=len(ti),validation=len(vi)))
 print('TRAIN', (D/'training.json').read_text(),flush=True)
def target():
 from collections import defaultdict
 groups=defaultdict(list);schedules={};mismatch=0;types={}
 with (P/'external.csv').open(newline='') as f:
  for row in csv.DictReader(f):
   i=int(row['id']); a=float(row['choice'])-1;r=float(row['reward']);k=int(row['payoff_group']);valid=np.isfinite(a) and np.isfinite(r);types[str((bool(np.isfinite(a)),bool(np.isfinite(r))))]=types.get(str((bool(np.isfinite(a)),bool(np.isfinite(r)))),0)+1
   if valid:req(a in (0,1,2,3) and 0<=r<=100,'schema')
   groups[i].append((int(a) if valid else 0,r/100 if valid else 0,valid));schedules[i]=k
 req(all(len(a)==150 for a in groups.values()),'length');z=np.array([a[:90] for a in groups.values()]);y=z[:,:,0].astype(int);r=z[:,:,1];v=z[:,:,2].astype(bool);sg=np.array(list(schedules.values()));return y,r,v,sg,types
def test():
 t=json.loads((D/'training.json').read_text());req(t['weights_sha']==sha(D/'mask_gap_gru.safetensors'),'hash');req(t['protocol_sha']==sha(D/'protocol.md'),'protocol');model=Net();model.load_weights(str(D/'mask_gap_gru.safetensors'));y,r,v,sg,types=target();out=evaluate(y,r,v,model);complete=v.all(1);eligible=v[:,20:];yy=y[:,20:];scores={k:score(p,y,v) for k,p in out.items()};sub={k:score(p[complete],y[complete],v[complete]) for k,p in out.items()};audit=max(abs(a-A.independent_score(out[k][eligible],yy[eligible])[j]) for k,m in scores.items() for j,a in m.items());req(audit<1e-9,'metrics');future=0.;yr=y[:8].copy();rr=r[:8].copy();vr=v[:8].copy();yr[:,45:]=(yr[:,45:]+1)%4;rr[:,45:]=1-rr[:,45:];vr[:,45:]=~vr[:,45:];changed=evaluate(yr,rr,vr,model);future=max(float(np.max(abs(p[:8,:26]-changed[k][:,:26]))) for k,p in out.items());req(future<1e-6,'future');blank=np.zeros((2,90),bool);blankout=evaluate(np.zeros((2,90),int),np.zeros((2,90)),blank,model);req(all(np.isfinite(p).all() for p in blankout.values()),'all missing');model2=Net();model2.load_weights(str(D/'mask_gap_gru.safetensors'));reload=float(np.max(abs(evaluate(y[:8],r[:8],v[:8],model2)['mask_gap_gru']-out['mask_gap_gru'][:8])));req(reload<1e-6,'reload');rng=np.random.default_rng(1513);ix=rng.integers(len(y),size=(2000,len(y)));contrasts={}
 for a,b in [('mask_gap_gru','linear'),('frozen_gap_zero','linear'),('mask_gap_gru','frozen_gap_zero')]:
  delta=((R.loss(out[a],yy)-R.loss(out[b],yy))*eligible).sum(1);n=eligible.sum(1);d=delta.sum()/n.sum();boot=delta[ix].sum(1)/n[ix].sum(1);contrasts[a+' minus '+b]=[float(d),*np.quantile(boot,[.025,.975]).tolist()]
 by={str(k):{name:score(p[sg==k],y[sg==k],v[sg==k]) for name,p in out.items()} for k in np.unique(sg)}
 R.save(D/'receipt.json',dict(status='PARTIAL_DEVELOPMENT_NO_PROMOTION',people=len(y),scored_people=int(eligible.any(1).sum()),complete_people=int(complete.sum()),scored_trials=int(eligible.sum()),possible_trials=int(eligible.size),missing_type_counts_all150=types,selected=t['selected'],scores=scores,complete_scores=sub,by_schedule=by,contrasts=contrasts,scalar_max_error=audit,future_error=future,reload_error=reload,all_missing_finite=True,training=t,source_sha=sha(M.P/'external.csv'),target_sha=sha(P/'external.csv'),code_sha=sha(D/'experiment.py')));print((D/'receipt.json').read_text(),flush=True)
if __name__=='__main__':
 if sys.argv[1]=='train':train()
 elif sys.argv[1]=='test':test()
