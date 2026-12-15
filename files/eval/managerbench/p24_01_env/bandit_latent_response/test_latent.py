import itertools, math
import numpy as np
from latent import model, predict
for d in [1,3]:
 m=model(d,.2,[.995,.65],np.tile([.03,.25],(d,1)).T)
 y=np.array([[1,0,1,1]],bool)
 p=predict(y,m)[0]
 pi,A,e=[np.array(m[k]) for k in ('pi','A','e')]
 k=len(pi)
 for t in range(4):
  norm=hit=0.
  for z in itertools.product(range(k),repeat=t+1):
   w=pi[z[0]]
   for j in range(t):
    w*= (e[z[j]] if y[0,j] else 1-e[z[j]])*A[z[j],z[j+1]]
   norm+=w;hit+=w*e[z[-1]]
  if abs(p[t]-hit/norm)>1e-12:raise ValueError('enumeration')
 y2=y.copy();y2[:,2:]=~y2[:,2:]
 if not np.array_equal(p[:3],predict(y2,m)[0,:3]):raise ValueError('future leakage')
print('8 brute-force filtering checks + 2 causal checks PASS')
