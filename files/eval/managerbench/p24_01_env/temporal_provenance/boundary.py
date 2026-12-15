import pathlib,sys,hashlib,json,math
import numpy as np
old=pathlib.Path(sys.argv[1]).resolve();sys.path.insert(0,str(old))
src=(old/'verified.py').read_text(); ns={'__file__':str(old/'verified.py')};exec(src[:src.index('n=np.zeros')],ns)
dev=ns['dev'];raw=(old/'params.json').read_bytes();h=hashlib.sha256(raw).hexdigest()
if h!='3fc0ba7e253c8ee8fadaed8e4f00847000d4033ad77831ceaf2a45fef377528a':raise ValueError('frozen params')
d=json.loads(raw);p,mu,v,b,pi,P,Q,M,V=[np.array(d[k]) for k in ('p','mu','v','b','pi','transition','categorical','residual_mean','residual_variance')]
# Reuse exact prior history update and score kernel, without fitting.
ns.update(p=p,mu=mu,v=v,b=b,pi=pi,P=P,Q=Q,M=M,V=V,stat=np.array([P[1,0],P[0,1]])/sum([P[1,0],P[0,1]]))
exec(src[src.index('def personal('):src.index('# reuse exact')],ns)
code=src[src.index('def score('):src.index("modes=['population'")];exec(code,ns)
# Explicit alternative: restart latent distribution only, not personal memory, at observed change of task.
reset=code.replace('def score(g,mode):','def reset_score(g,mode):').replace('elif t:w=w@P','elif t:w=pi.copy() if c//2 != g[t-1][0]//2 else w@P')
exec(reset,ns)
results={m:[ns['score'](g,m) for g in dev] for m in ('static','online','hmm','open')};results['hmm_reset']=[ns['reset_score'](g,'hmm') for g in dev];results['open_reset']=[ns['reset_score'](g,'open') for g in dev]
prior=json.loads((old/'receipt.json').read_text())
if not np.allclose(np.concatenate(results['hmm']).mean(0),prior['metrics']['hmm'],rtol=0,atol=1e-12):raise ValueError('prior replay mismatch')
checks=0
for g in dev:
 for cut in (72,100):
  g2=list(g);c,a,y=g2[cut];g2[cut]=(c,a,y+.5 if y is not None else y)
  for m in ('hmm','open'):
   n=sum(a>=0 for c,a,y in g[20:cut]);
   if not np.array_equal(ns['reset_score'](g,m)[:n],ns['reset_score'](g2,m)[:n]):raise ValueError('future leak')
   checks+=1
rng=np.random.default_rng(42);ix=rng.integers(0,len(dev),(4000,len(dev)))
contrasts={}
for a,bm in [('hmm_reset','hmm'),('open_reset','open'),('hmm_reset','online')]:
 diff=np.array([(x[:,0]-y[:,0]).mean() for x,y in zip(results[a],results[bm])]);contrasts[a+' minus '+bm]=[float(diff.mean()),*np.quantile(diff[ix].mean(1),[.025,.975]).tolist()]
r={'status':'RETROSPECTIVE_DEVELOPMENT_ONLY','params_digest':h,'dev_people':len(dev),'query':sum(len(x) for x in results['hmm']),'metrics_order':['joint_nll','category_nll','brier','rt_coverage90'],'metrics':{m:np.concatenate(x).mean(0).tolist() for m,x in results.items()},'contrasts':contrasts,'prefix_checks':checks,'prior_replay_match':True,'new_fit':False,'holdout_accessed':False,'numpy':np.__version__}
pathlib.Path('boundary.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
