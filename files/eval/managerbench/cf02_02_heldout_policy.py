"""CF02.02 locked internal RCT holdout; no live action or individual causal labels."""
import hashlib,json,sys,platform
from pathlib import Path
from importlib.metadata import version
import numpy as np
import pyreadr
from scipy.stats import norm
from sklearn.base import BaseEstimator,ClassifierMixin
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import StratifiedKFold
from econml.dml import CausalForestDML
from econml.dr import DRLearner
from econml.metalearners import TLearner,XLearner
class KnownHalf(ClassifierMixin,BaseEstimator):
    def fit(self,X,y,sample_weight=None):
        self.classes_=np.array([0,1]); self.n_features_in_=X.shape[1]; return self
    def predict_proba(self,X): return np.full((len(X),2),.5)
    def predict(self,X): return np.zeros(len(X),dtype=int)
def check(ok,msg):
    if not ok: raise ValueError(msg)
def rf(): return RandomForestRegressor(n_estimators=80,min_samples_leaf=25,random_state=1218,n_jobs=1)
def sha(x): return hashlib.sha256(x).hexdigest()
p=Path("WSCdata.rda"); digest=sha(p.read_bytes())
check(digest=="b47be7d8f2c0d54af9cc71f3602183e61307a964e701a2cdcf3944bcef85286b","source")
features=["mathPre","vocabPre","calc","mathLike","books","mathSel"]
d=pyreadr.read_r(str(p))["WSCdata"][["mathGrp","mathPost"]+features]
check(len(d)==2200 and not d.isna().any().any(),"sample")
ix=np.random.default_rng(1218).permutation(len(d)); tr,te=ix[:1540],ix[1540:]
check(len(np.intersect1d(tr,te))==0 and len(np.unique(ix))==2200,"split")
X=d[features].to_numpy(float); A=d.mathGrp.to_numpy(int); Y=d.mathPost.to_numpy(float)
x,a,y=X[tr],A[tr],Y[tr]; xt,at,yt=X[te],A[te],Y[te]
folds=list(StratifiedKFold(5,shuffle=True,random_state=1218).split(x,a))
models={
 "causal_forest":CausalForestDML(model_y=rf(),model_t=KnownHalf(),discrete_treatment=True,cv=folds,n_estimators=200,min_samples_leaf=25,honest=True,random_state=1218,n_jobs=1),
 "dr_learner":DRLearner(model_regression=rf(),model_propensity=KnownHalf(),model_final=rf(),cv=folds,random_state=1218),
 "t_learner":TLearner(models=rf()),
 "x_learner":XLearner(models=rf(),cate_models=rf(),propensity_model=KnownHalf())
}
pred={}
for name,m in models.items():
    m.fit(y,a,X=x)
    pred[name]=np.asarray(m.effect(xt)).reshape(-1)
# R-learner: orthogonalized weighted regression, all outcome predictions OOF in train.
oof=np.full(len(tr),np.nan)
for fit,val in folds:
    check(not np.intersect1d(fit,val).size,"fold overlap")
    oof[val]=rf().fit(x[fit],y[fit]).predict(x[val])
check(np.isfinite(oof).all(),"oof")
res=a-.5
pred["r_learner"]=rf().fit(x,(y-oof)/res,sample_weight=res**2).predict(xt)
ate=float(y[a==1].mean()-y[a==0].mean())
for v in pred.values(): check(v.shape==(len(te),) and np.isfinite(v).all(),"prediction")
# All policy decisions frozen using X only, before computing heldout rewards.
policies={k:(v>0).astype(float) for k,v in pred.items()}
policies.update(all_vocabulary=np.zeros(len(te)),all_math=np.ones(len(te)),random_half=np.full(len(te),.5),preference=xt[:,features.index("mathSel")],train_ate_sign=np.full(len(te),float(ate>0)))
# common outcome nuisance trained only on train; evaluator never fits heldout outcomes.
mu=np.column_stack([rf().fit(x[a==k],y[a==k]).predict(xt) for k in (0,1)])
g0=mu[:,0]+2*(1-at)*(yt-mu[:,0]);g1=mu[:,1]+2*at*(yt-mu[:,1])
tau=g1-g0
marg=rf().fit(x,y).predict(xt)
def ci(v,z=norm.ppf(.975)):
    p=float(v.mean());s=float(v.std(ddof=1)/np.sqrt(len(v)));return [p-z*s,p+z*s]
out={}
for name,q in policies.items():
    check(np.isin(q,[0,.5,1]).all(),"policy")
    dr=q*g1+(1-q)*g0
    delta=dr-g1
    ips=2*(q*at+(1-q)*(1-at))*yt
    check(np.allclose(dr-g0,q*tau),"independent contrast identity")
    record=dict(math_fraction=float(q.mean()),dr_value=float(dr.mean()),dr_ci95=ci(dr),ips_value=float(ips.mean()),delta_vs_all_math=float(delta.mean()),delta_ci95=ci(delta),delta_ci99=ci(delta,norm.ppf(.995)),delta_vs_vocab=float((dr-g0).mean()),delta_vocab_ci95=ci(dr-g0),matched=int(np.sum(q==at)) if name!="random_half" else None)
    if name in pred:
        v=pred[name]
        record.update(cate_mean=float(v.mean()),cate_sd=float(v.std(ddof=1)),r_loss=float(np.mean((yt-marg-(at-.5)*v)**2)),dr_pseudo_mse=float(np.mean((tau-v)**2)))
    out[name]=record
out["train_ate_sign"]["r_loss"]=float(np.mean((yt-marg-(at-.5)*ate)**2))
out["train_ate_sign"]["dr_pseudo_mse"]=float(np.mean((tau-ate)**2))
result=dict(python=sys.version.split()[0],machine=platform.machine(),versions={k:version(k) for k in ["econml","numpy","scikit-learn","pyreadr","scipy","pandas"]},data_sha256=digest,train_n=len(tr),test_n=len(te),train_sha256=sha(tr.astype("<i8").tobytes()),test_sha256=sha(te.astype("<i8").tobytes()),train_math=int(a.sum()),test_math=int(at.sum()),train_ate=ate,features=features,design_propensity=.5,true_no_action="NOT_IDENTIFIED",policies=out,promotable=[k for k in pred if out[k]["delta_ci99"][0]>0])
print(json.dumps(result,indent=2,allow_nan=False))
