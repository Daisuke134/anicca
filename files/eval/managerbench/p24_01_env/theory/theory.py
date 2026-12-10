"""Use actual pinned MIT CPT classes and native sklearn gradient boosting."""
import ast,json,hashlib,os
from pathlib import Path
import numpy as np
from scipy.optimize import minimize
from scipy.special import expit
from sklearn.ensemble import GradientBoostingClassifier
os.umask(0o077)
def need(x,m):
 if not x:raise ValueError(m)
def fh(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):
 with open(p) as f:return [json.loads(l) for l in f]
sel=json.load(open('selection_receipt.json'))
need(fh('cptcode.py')==sel['cpt_source_sha256'],'CPT source')
# Exact original class definitions. No graphical environment classes needed.
tree=ast.parse(Path('cptcode.py').read_text())
wanted={'Outcome','Prospect','ValueFunction','WeightingFunction','Individual'}
nodes=[n for n in tree.body if isinstance(n,ast.ClassDef) and n.name in wanted]
need({n.name for n in nodes}==wanted,'class coverage')
ns={'np':np}
exec(compile(ast.Module(body=nodes,type_ignores=[]),'upstream_cptcode.py','exec'),ns)
Outcome,Prospect,Individual=(ns[k] for k in ('Outcome','Prospect','Individual'))
cpt=Individual(lampda=2.25,alpha=.88,beta=.88,gamma=.61,delta=.69)
linear=Individual()
def value(model,h,l,p):
 return model.V_of_f(Prospect(outcomes=[Outcome(size=h,probability=p),Outcome(size=l,probability=1-p)]))
def w(p,g):return p**g/(p**g+(1-p)**g)**(1/g)
# Independent analytic checks of actual upstream valuation.
checks=[(value(cpt,1,0,.5),w(.5,.61)),(value(cpt,0,-1,.5),-2.25*w(.5,.69)),(value(cpt,1,-1,.5),w(.5,.61)-2.25*w(.5,.69)),(value(linear,3,-2,.25),-.75),(value(cpt,1,1,.4),1.)]
need(all(abs(a-b)<1e-12 for a,b in checks),'CPT analytic check')
def features(r):
 h,l,p,H,L,P=r['lotteries']
 scale=max(abs(h),abs(l),abs(H),abs(L),1e-12)
 h,l,H,L=[x/scale for x in [h,l,H,L]]
 ev=H*P+L*(1-P)-h*p-l*(1-p)
 diff=value(cpt,H,L,P)-value(cpt,h,l,p)
 return [h,l,p,H,L,P,ev,diff]
def source(s,labels=True):
 f=s+'_inputs.jsonl';need(fh(f)==sel['files_sha256'][f],'inputs');a=read(f)
 if labels:
  f=s+'_labels.jsonl';need(fh(f)==sel['files_sha256'][f],'labels')
  lab={r['id']:r for r in read(f)}
  for r in a:
   y=list(lab[r['id']]['choices'].values());r['n']=len(y);r['q']=sum(y)/len(y)
 return a
tr=source('dev_train');X=np.asarray([features(r) for r in tr]);n=np.array([r['n'] for r in tr]);q=np.array([r['q'] for r in tr])
def trainlog(x):
 def loss(t):
  z=t[0]+t[1]*x
  return float(np.sum(n*(np.logaddexp(0,z)-q*z))/n.sum())
 r=minimize(loss,[0.,1.],bounds=[(-20,20),(0,100)],method='L-BFGS-B')
 need(r.success and np.all(np.isfinite(r.x)),'logistic fit')
 return r.x.tolist()
ev=trainlog(X[:,-2]);ct=trainlog(X[:,-1]);pop=float((n@q+1)/(n.sum()+2))
# Two weighted pseudo rows per group, preserving exact binomial loss weights.
xx=np.repeat(X,2,axis=0);yy=np.tile([0,1],len(tr));ww=np.column_stack((n*(1-q),n*q)).ravel()
def gb(x):
 m=GradientBoostingClassifier(n_estimators=30,max_depth=2,learning_rate=.05,min_samples_leaf=20,random_state=1208)
 m.fit(x,yy,sample_weight=ww);return m
raw=gb(xx[:,:-1]);aug=gb(xx)
def ce(p,q):
 p=np.clip(p,1e-12,1-1e-12);return float(-q*np.log(p)-(1-q)*np.log1p(-p))
def predict(rs):
 x=np.asarray([features(r) for r in rs])
 for i,r in enumerate(rs):
  r['theory']={'population':pop,'ev':float(expit(ev[0]+ev[1]*x[i,-2])),'cpt':float(expit(ct[0]+ct[1]*x[i,-1])),'raw_gb':float(raw.predict_proba(x[i:i+1,:-1])[0,1]),'cpt_gb':float(aug.predict_proba(x[i:i+1])[0,1])}
 return rs
v=predict(source('dev_validation'));t=predict(source('external',False))
for s,rs in [('dev_validation',v),('external',t)]:
 # No labels in prediction artifact.
 with open(s+'_theory.jsonl','w') as f:
  for r in rs:f.write(json.dumps({k:r[k] for k in ['id','prompt','theory']},allow_nan=False)+'\n')
vc={k:float(np.mean([ce(r['theory'][k],r['q']) for r in v])) for k in v[0]['theory']}
best=min(['ev','cpt','raw_gb','cpt_gb'],key=vc.get)
out={'upstream_classes':sorted(wanted),'analytic_checks':len(checks),'max_analytic_error':max(abs(a-b) for a,b in checks),'train_n':int(n.sum()),'train_groups':len(tr),'population':pop,'ev_logit':ev,'cpt_logit':ct,'dev_validation_macro_ce':vc,'selected_theory':best,'theory_prediction_sha256':{s:fh(s+'_theory.jsonl') for s in ['dev_validation','external']},'limits':'CPT classes reused exactly with fixed canonical parameters and normalized relative payoffs, fitted observation link. GradientBoostingClassifier with CPT feature is not BEAST-GB. No RL fitting.'}
Path('theory_receipt.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
