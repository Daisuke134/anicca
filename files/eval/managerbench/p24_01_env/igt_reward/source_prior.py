"""Reconstruct previous source-only Markov prior without consuming retired test."""
from reward import *
y,_=source(trainnames)
p=(np.bincount(y[:,20:].ravel(),minlength=4)+1)/(y[:,20:].size+4)
c=np.zeros((4,4));np.add.at(c,(y[:,19:89].ravel(),y[:,20:].ravel()),1)
m=(c+10*p)/(c.sum(1,keepdims=True)+10)
w=json.loads((D/'weights.json').read_text()) if (D/'weights.json').exists() else None
if w:
 err=max(np.max(abs(p-w['prior'])),np.max(abs(m-w['markov'])))
 if err!=0:raise ValueError('prior mismatch')
 save(D/'source_prior_audit.json',dict(max_abs_error=float(err),train=len(y),status='PASS'))
 print((D/'source_prior_audit.json').read_text())
else:
 out=D.parent/'igt-matched-20261214'/'weights.json'
 if out.exists():raise FileExistsError(out)
 out.parent.mkdir(exist_ok=True)
 save(out,dict(prior=p.tolist(),markov=m.tolist()))
 print('reconstructed source-only prior; old-file digest differs from historical weight bundle')
