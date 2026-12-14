import pathlib,sys,json,csv,hashlib,time,math
import numpy as np
D=pathlib.Path(__file__).resolve().parent; P=D.parent/'bandit-joint-rare-audit-20261215'
sys.path.insert(0,str(P))
import rare as B
J=B.J; E=J.E; M=E.M; A=E.A; R=E.R
def req(x,msg):
 if not x: raise ValueError(msg)
def sig(x):return J.sig(x)
def gru_weights(m):
 g=m.gru
 return tuple(np.array(x,dtype=float) for x in (g.Wx,g.Wh,g.b,g.bhn,m.head.weight,m.head.bias))
def step(h,x,w):
 wx,wh,b,bhn,hw,hb=w
 z=x@wx.T+b; hp=h@wh.T
 r,u=np.split(sig(z[...,:16]+hp[...,:16]),2,-1)
 n=np.tanh(z[...,16:]+r*(hp[...,16:]+bhn))
 h=(1-u)*n+u*h
 return h,(h@hw.T+hb)[...,0]
def soft(z):
 p=np.exp(z-z.max(-1,keepdims=True));return p/p.sum(-1,keepdims=True)
def source():
 y,r,v,sg,_=E.target()
 table={}; ix={}; mismatch=0
 with (E.P/'external.csv').open(newline='') as f:
  for row in csv.DictReader(f):
   i=int(row['id']);k=int(row['payoff_group']);j=ix.get(i,0);ix[i]=j+1
   pay=np.array([float(row['reward_c'+str(a)]) for a in range(1,5)])/100
   req(np.isfinite(pay).all() and ((pay>=0)&(pay<=1)).all(),'schedule')
   if (k,j) in table:req(np.array_equal(table[k,j],pay),'schedule alignment')
   else:table[k,j]=pay
   a=float(row['choice']); rr=float(row['reward'])
   if np.isfinite(a) and np.isfinite(rr):mismatch+=int(abs(pay[int(a)-1]-rr/100)>1e-10)
 req(mismatch==0,'reward alignment')
 return y,r,v,sg,{k:np.array([table[k,t] for t in range(90)]) for k in [2,3]}
def rollout(y0,r0,v0,pay,mode,weights,uniform=None,teacher=False):
 cw,rw,w,priorresp=weights
 n=len(y0);T=90;K=len(R.grid);a,alpha,lam,beta=R.grid.T
 m=np.array(A.wold['markov']);prior=np.array(A.wold['prior']);coef=np.array(M.w['heads']['reward']['linear'][0])
 count=np.zeros((n,4));sums=count.copy();trans=np.zeros((n,4,4));last=np.full(n,-1);Q=np.zeros((n,K,4));mix=np.broadcast_to(np.array(M.w['mixtures']['reward']),(n,K)).copy()
 rc=np.zeros(n);rg=np.zeros(n);lr=np.zeros(n);rv=np.zeros(n,bool);rcnt=np.zeros((n,2,2));ch=np.zeros((n,4,8));rh=np.zeros((n,8))
 ys=np.zeros((n,T),int);rs=np.zeros((n,T));vs=np.zeros((n,T),bool);one=np.zeros((n,T,4));ps=[];qs=[]
 ii=np.arange(n)
 if isinstance(mode,dict):
  pi,AA,ee=[np.array(mode[k]) for k in ('pi','A','e')]; posterior=np.broadcast_to(pi,(n,len(pi))).copy()
 for t in range(T):
  pg=soft(Q*beta[None,:,None]);pvl=np.einsum('nk,nkc->nc',mix,pg);row=trans[ii,np.maximum(last,0)];pm=(row+4*m[np.maximum(last,0)])/(row.sum(1,keepdims=True)+4);pm=np.where((last>=0)[:,None],pm,prior)
  hy=.75*pm+.25*pvl
  recent=one[:,max(0,t-5):t].sum(1)/max(1,min(t,5)); prev=one[:,t-1] if t else np.zeros((n,4));freq=(count+1)/(count.sum(1,keepdims=True)+4)
  xf=np.stack([np.log(hy),np.log(pm),np.log(pvl),freq,recent,prev,np.tanh(sums/np.maximum(count,1)),np.full_like(hy,t/90)],-1)
  linear=soft(np.log(hy)+xf@coef)
  inp=np.stack([prev,prev*(rs[:,t-1,None] if t else 0),np.broadcast_to(rv[:,None],(n,4)),np.broadcast_to(np.minimum(rg[:,None]/10,1),(n,4))],-1)
  ch,z=step(ch,inp,cw);gq=soft(np.log(linear)+z)
  b=(rc+20*w['p0'])/(t+20)
  entropy=-(gq*np.log(gq)).sum(-1) if t>=20 else np.full(n,np.log(4))
  x=np.stack([b,vs[:,max(0,t-5):t].sum(1)/max(1,min(t,5)),rv.astype(float),np.minimum(rg/10,1),lr,np.full(n,t/90),entropy/np.log(4)],-1)
  rh,z=step(rh,x,rw);gr=sig(J.logit(b)+z)
  # Logistic uses frozen GRU entropy, as in prior matched audit, even though action policy is linear.
  log=sig(J.logit(b)+np.c_[np.ones(n),x]@np.array(w['logistic']))
  rr=rcnt[ii,rv.astype(int)];mark=(rr[:,1]+20*priorresp[rv.astype(int)])/(rr.sum(1)+20) if t else np.full(n,w['p0'])
  if mode=='markov':p,q=mark,pm
  elif mode=='pvl':p,q=b,hy
  elif mode=='linear':p,q=log,linear
  elif mode=='gru':p,q=gr,J.temp(gq,w['temperature'])
  elif mode=='response_markov':p,q=mark,J.temp(gq,w['temperature'])
  elif mode=='response_logistic':p,q=log,J.temp(gq,w['temperature'])
  elif mode=='response_beta':p,q=b,J.temp(gq,w['temperature'])
  elif isinstance(mode,dict):p,q=posterior@ee,J.temp(gq,w['temperature'])
  elif isinstance(mode,tuple):
   blend,bias,slope=mode; p=sig(J.logit(np.clip(gr,1e-9,1-1e-9))+bias+slope*max(0,t-20)/70);q=(1-blend)*linear+blend*J.temp(gq,w['temperature'])
  else:raise ValueError(mode)
  req(np.isfinite(p).all() and np.isfinite(q).all() and np.max(abs(q.sum(1)-1))<1e-10,'probability')
  if t>=20:ps.append(p.copy());qs.append(q.copy())
  if teacher or t<20:yy=y0[:,t];vv=v0[:,t];reward=r0[:,t]
  else:
   vv=uniform[:,t-20,0]<p;yy=np.minimum((uniform[:,t-20,1,None]>np.cumsum(q,1)).sum(1),3);yy=np.where(vv,yy,0);reward=np.where(vv,pay[t,yy],0)
  if isinstance(mode,dict):
   posterior*=np.where(vv[:,None],ee,1-ee);posterior/=posterior.sum(1,keepdims=True);posterior=posterior@AA
  ys[:,t]=yy;vs[:,t]=vv;rs[:,t]=reward;one[:,t]=np.eye(4)[yy]*vv[:,None]
  if t:rcnt[ii,rv.astype(int),vv.astype(int)]+=1
  rc+=vv;rg=np.where(vv,0,rg+1);lr=np.where(vv,reward,lr);rv=vv.copy()
  i=np.flatnonzero(vv);j=yy[i];old=last[i];has=old>=0;trans[i[has],old[has],j[has]]+=1;last[i]=j;count[i,j]+=1;sums[i,j]+=reward[i];mix[i]*=pg[i,:,j];mix[i]/=mix[i].sum(1,keepdims=True)
  u=np.where(reward[i,None]>=0,1,-lam[None,:])*abs(reward[i,None])**alpha[None,:];iii=i[:,None];jj=np.arange(K)[None,:];aa=j[:,None];Q[iii,jj,aa]+=a[None,:]*(u-Q[iii,jj,aa])
 return ys,rs,vs,np.stack(ps,1),np.stack(qs,1)
def summaries(y,r,v):
 z=np.where(v,y+1,0);z=z[:,20:];v=v[:,20:];r=r[:,20:]
 freq=np.bincount(z.ravel(),minlength=5)/z.size
 trans=np.bincount((z[:,:-1]*5+z[:,1:]).ravel(),minlength=25).reshape(5,5);trans=trans/trans.sum()
 runs=np.zeros(5)
 for row in v:
  length=0
  for b in np.r_[row,True]:
   if not b:length+=1
   elif length:runs[min(length,5)-1]+=1;length=0
 runs=runs/max(1,runs.sum())
 return dict(freq=freq,trans=trans,runs=runs,timeout=(~v).sum(1),reward=r.sum(1),by_horizon=np.array([(~v[:,a:b]).mean() for a,b in [(0,10),(10,30),(30,70)]]))
def dist(s,t):
 return dict(timeout_mean=float(s['timeout'].mean()),reward_mean=float(s['reward'].mean()),timeout_w1=float(np.abs(np.sort(s['timeout'])-np.sort(t['timeout'])).mean()),reward_w1=float(np.abs(np.sort(s['reward'])-np.sort(t['reward'])).mean()),freq_tv=float(abs(s['freq']-t['freq']).sum()/2),transition_tv=float(abs(s['trans']-t['trans']).sum()/2),run_tv=float(abs(s['runs']-t['runs']).sum()/2),timeout_rate_by_horizon=s['by_horizon'].tolist())
def main():
 start=time.monotonic();w=json.loads((J.D/'weights.json').read_text());prev=json.loads((J.P/'training.json').read_text());req(J.sha(J.D/'response_gru.safetensors')==w['gru_sha'] and J.sha(J.P/'mask_gap_gru.safetensors')==prev['weights_sha'],'checkpoint')
 y,r,v,sg,pay=source();test=np.flatnonzero(sg==4);dev=np.flatnonzero(sg!=4);rank=sorted(dev,key=lambda i:hashlib.sha256(f'joint1515:{i}'.encode()).hexdigest());tr=np.array(rank[len(rank)//5:]);_,p0=B.markov(v,tr,w['p0'])
 c=E.Net();c.load_weights(str(J.P/'mask_gap_gru.safetensors'));g=J.Net();g.load_weights(str(J.D/'response_gru.safetensors'));weights=(gru_weights(c),gru_weights(g),w,np.array(p0))
 # Replay exact original native forwards before generation.
 yy,rr,vv=y[test],r[test],v[test];n=len(yy);q=E.evaluate(yy[:16],rr[:16],vv[:16],c)['mask_gap_gru'];x,b=J.response_features(vv[:16],rr[:16],q,w['p0']);p=J.gp(g,x,b)[:,20:]
 _,_,_,pp,qq=rollout(yy[:16],rr[:16],vv[:16],pay,'gru',weights,teacher=True)
 err=[float(np.max(abs(pp-p))),float(np.max(abs(qq-J.temp(q,w['temperature']))))];req(max(err)<2e-6,'native replay '+str(err))
 actual=summaries(yy,rr,vv);results={};means={};reps=16
 for mode in ['markov','pvl','linear','gru']:
  rows=[];counts=[]
  for seed in range(1516,1516+reps):
   u=np.random.default_rng(seed).random((n,70,2));a,b,z,_,_=rollout(yy[:,:20],rr[:,:20],vv[:,:20],pay,mode,weights,u)
   req(np.array_equal(a[:,:20],yy[:,:20]) and np.array_equal(z[:,:20],vv[:,:20]),'prefix')
   req(np.max(abs(b[:,20:]-np.where(z[:,20:],pay[np.arange(20,90)[None,:],a[:,20:]],0)))==0,'generated reward')
   s=summaries(a,b,z);rows.append(dist(s,actual));counts.append(s['timeout']); 
  results[mode]={k:[float(np.mean([row[k] for row in rows])),float(np.std([row[k] for row in rows],ddof=1))] for k in rows[0] if k!='timeout_rate_by_horizon'}
  results[mode]['horizon']=np.mean([row['timeout_rate_by_horizon'] for row in rows],0).tolist();means[mode]=np.mean(counts,0);print(mode,results[mode],flush=True)
 # Future labels absent from simulator inputs by construction, and repeated seed deterministic.
 u=np.random.default_rng(1516).random((8,70,2))
 a=rollout(yy[:8,:20],rr[:8,:20],vv[:8,:20],pay,'gru',weights,u);b=rollout(yy[:8,:20],rr[:8,:20],vv[:8,:20],pay,'gru',weights,u);req(all(np.array_equal(x,y) for x,y in zip(a,b)),'determinism')
 ix=np.random.default_rng(1517).integers(n,size=(2000,n));contr={}
 for k in ['markov','pvl','linear']:
  d=abs(means['gru']-actual['timeout'])-abs(means[k]-actual['timeout']);contr[k]=[float(d.mean()),*np.quantile(d[ix].mean(1),[.025,.975]).tolist()]
 receipt=dict(status='PARTIAL_DEVELOPMENT_NO_PROMOTION',people=n,replications=reps,generated_trials=n*70*reps*4,actual=dict(timeout_mean=float(actual['timeout'].mean()),reward_mean=float(actual['reward'].mean()),freq=actual['freq'].tolist(),run_hist=actual['runs'].tolist(),horizon=actual['by_horizon'].tolist()),results=results,paired_timeout_mae_contrasts=contr,native_replay_max_error=err,deterministic=True,source_sha=J.sha(E.P/'external.csv'),response_sha=w['gru_sha'],choice_sha=prev['weights_sha'],protocol_sha=J.sha(D/'protocol.md'),code_sha=J.sha(D/'rollout.py'),seconds=time.monotonic()-start)
 (D/'receipt.json').write_text(json.dumps(receipt,indent=2,sort_keys=True)+'\n');print(json.dumps(receipt,indent=2))
if __name__=='__main__':main()
