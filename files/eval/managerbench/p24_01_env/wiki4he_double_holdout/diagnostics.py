import audit as a
import json, numpy as np
D=a.D; W=a.W
# fixed baselines only; post-hoc failure diagnostics, never model selection
mat={name:np.full((len(a.parts[2]),len(a.C)),np.nan) for name in ('personal','semantic','semantic_donor','personal_donor')}
for ii,i in enumerate(a.parts[2]):
 j=min(a.parts[0],key=lambda j:a.h('wiki4he-donor:'+str(i)+':'+str(j)))
 for kk,k in enumerate(a.C):
  v=a.data[i][1][k]
  if v is None:continue
  y=int(v>=4)
  for name,p in [('personal',a.pred(i,k)['personal']),('semantic',a.pred(i,k)['semantic']),('personal_donor',a.pred(j,k)['personal']),('semantic_donor',a.pred(j,k)['semantic'])]:
   p=max(1e-8,min(1-1e-8,p));mat[name][ii,kk]=-a.math.log(p if y else 1-p)
rng=np.random.default_rng(20261214)
def contrast(x,y):
 m=mat[x]-mat[y]; vals=[]
 for _ in range(4000):
  ri=rng.integers(0,m.shape[0],m.shape[0]);qi=rng.integers(0,m.shape[1],m.shape[1])
  z=m[np.ix_(ri,qi)]
  if np.isfinite(z).any():vals.append(np.nanmean(z))
 return {'delta':float(np.nanmean(m)),'ci95':np.quantile(vals,[.025,.975]).tolist()}
out={'status':'post-hoc descriptive only','families':{fam:{k:float(np.nanmean(m[:,start:end])) for k,m in mat.items()} for fam,start,end in [('Incentives',0,4),('Experience',4,9)]},'personal_minus_donor':contrast('personal','personal_donor'),'duplicate_test_groups':sum(sum(i in a.parts[2] for i in g)>1 for g in a.groups.values())}
(D/'diagnostics.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out))
