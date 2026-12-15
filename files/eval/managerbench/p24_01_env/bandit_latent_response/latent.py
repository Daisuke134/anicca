import numpy as np
def model(d,low,e,h):
 pi=np.zeros(2*d);pi[0]=1-low;pi[d]=low
 a=np.zeros((2*d,2*d))
 for s in range(2):
  for j in range(d):
   a[s*d+j,(1-s)*d]=h[s,j]
   a[s*d+j,s*d+min(j+1,d-1)]=1-h[s,j]
 return dict(d=d,pi=pi.tolist(),A=a.tolist(),e=np.repeat(e,d).tolist(),hazard=np.asarray(h).tolist())
def predict(y,m):
 pi,A,e=[np.asarray(m[k],float) for k in ('pi','A','e')]
 q=np.broadcast_to(pi,(len(y),len(pi))).copy();p=[]
 for t in range(y.shape[1]):
  p.append(q@e)
  q*=np.where(y[:,t,None],e,1-e);q/=q.sum(1,keepdims=True);q=q@A
 return np.stack(p,1)
def fit(y,d,initial):
 m=model(d,.1 if initial==0 else .3,[.995,.65] if initial==0 else [.98,.35],np.tile([.03,.25] if initial==0 else [.01,.10],(d,1)).T)
 n,T=y.shape;k=2*d;curve=[]
 for epoch in range(40):
  pi,A,e=[np.array(m[key]) for key in ('pi','A','e')]
  em=np.where(y[:,:,None],e,1-e);f=np.empty((n,T,k));scale=np.empty((n,T));b=np.ones_like(f)
  for t in range(T):
   x=(pi if t==0 else f[:,t-1]@A)*em[:,t];scale[:,t]=x.sum(1);f[:,t]=x/scale[:,t,None]
  curve.append(float(np.log(scale).sum()))
  for t in range(T-2,-1,-1):
   b[:,t]=(em[:,t+1]*b[:,t+1])@A.T/scale[:,t+1,None]
  g=f*b;g/=g.sum(-1,keepdims=True)
  xi=np.zeros_like(A)
  for t in range(T-1):
   xi+=A*(f[:,t].T@(em[:,t+1]*b[:,t+1]/scale[:,t+1,None]))
  h=np.array([[(xi[s*d+j,(1-s)*d]+.1)/(xi[s*d+j].sum()+.2) for j in range(d)] for s in range(2)])
  ee=[float((np.sum(g[:,:,s*d:(s+1)*d]*y[:,:,None])+.1)/(g[:,:,s*d:(s+1)*d].sum()+.2)) for s in range(2)]
  low=float((g[:,0,d].sum()+.1)/(n+.2))
  m=model(d,low,ee,h)
 p=predict(y,m);ll=float(np.where(y,np.log(p),np.log1p(-p)).sum())
 return m,curve+[ll]
