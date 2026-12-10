"""Real WSCdata randomized-assignment ATE. Offline; no Manager or live action."""
import hashlib, json, platform, sys
from pathlib import Path
from importlib.metadata import version
import numpy as np
import pyreadr
import statsmodels.api as sm
from scipy.stats import norm, t as student_t
from sklearn.base import BaseEstimator, ClassifierMixin
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import StratifiedKFold
from econml.dml import LinearDML
from econml.dr import LinearDRLearner

class KnownHalf(ClassifierMixin, BaseEstimator):
    """Design probability, not fitted from outcomes."""
    def fit(self, X, y, sample_weight=None):
        self.classes_ = np.array([0,1])
        self.n_features_in_ = X.shape[1]
        return self
    def predict_proba(self, X):
        return np.full((len(X),2),0.5)
    def predict(self, X):
        return np.zeros(len(X),dtype=int)

def check(ok, reason):
    if not ok: raise ValueError(reason)

p=Path("WSCdata.rda")
sha=hashlib.sha256(p.read_bytes()).hexdigest()
check(sha=="b47be7d8f2c0d54af9cc71f3602183e61307a964e701a2cdcf3944bcef85286b","source hash")
# Only task-related pre-assignment covariates; no race, mental health or demographics.
features=["mathPre","vocabPre","calc","mathLike","books","mathSel"]
d=pyreadr.read_r(str(p))["WSCdata"][["mathGrp","mathPost"]+features]
check(len(d)==2200 and not d.isna().any().any(),"unexpected sample or missingness")
Y=d.mathPost.to_numpy(float); A=d.mathGrp.to_numpy(int); W=d[features].to_numpy(float)
check(set(A)=={0,1} and np.isfinite(Y).all() and np.isfinite(W).all(),"invalid data")
n=len(Y); y1=Y[A==1]; y0=Y[A==0]
v1=y1.var(ddof=1)/len(y1); v0=y0.var(ddof=1)/len(y0)
se=np.sqrt(v1+v0); df=(v1+v0)**2/(v1**2/(len(y1)-1)+v0**2/(len(y0)-1))
diff=y1.mean()-y0.mean()
def record(point, lo, hi, **extra):
    return dict(ate=float(point),ci95=[float(lo),float(hi)],width=float(hi-lo),**extra)
out={"difference_in_means":record(diff,diff-student_t.ppf(.975,df)*se,diff+student_t.ppf(.975,df)*se,se=float(se))}
ols=sm.OLS(Y,sm.add_constant(np.column_stack([A,W]))).fit(cov_type="HC2")
out["ancova_hc2"]=record(ols.params[1],*ols.conf_int()[1],se=float(ols.bse[1]))
def rf(seed): return RandomForestRegressor(n_estimators=80,min_samples_leaf=25,max_features=1.0,random_state=seed,n_jobs=1)
folds=list(StratifiedKFold(n_splits=5,shuffle=True,random_state=1216).split(W,A))
# No CATE covariates: one constant treatment effect, W used as nuisance controls.
dml=LinearDML(model_y=rf(1216),model_t=KnownHalf(),discrete_treatment=True,cv=folds,random_state=1216)
dml.fit(Y,A,W=W,inference="statsmodels")
out["econml_linear_dml"]=record(dml.ate(),*dml.ate_interval())
dr=LinearDRLearner(model_regression=rf(1216),model_propensity=KnownHalf(),cv=folds,random_state=1216)
dr.fit(Y,A,W=W,inference="statsmodels")
out["econml_linear_dr"]=record(dr.ate(),*dr.ate_interval())
# Independent AIPW arithmetic with separate-arm cross-fitted nuisance models.
mu=np.full((n,2),np.nan)
fold_id=np.full(n,-1)
for k,(tr,te) in enumerate(folds):
    check(not np.intersect1d(tr,te).size and (fold_id[te]==-1).all(),"fold leakage")
    fold_id[te]=k
    for a in (0,1):
        rows=tr[A[tr]==a]
        mu[te,a]=rf(1216).fit(W[rows],Y[rows]).predict(W[te])
check(np.isfinite(mu).all() and (fold_id>=0).all(),"incomplete OOF")
phi=mu[:,1]-mu[:,0]+2*A*(Y-mu[:,1])-2*(1-A)*(Y-mu[:,0])
point=phi.mean(); s=phi.std(ddof=1)/np.sqrt(n)
out["crossfit_aipw"]=record(point,point-norm.ppf(.975)*s,point+norm.ppf(.975)*s,se=float(s))
# Exact algebra: AIPW with constant zero outcome nuisance equals Horvitz-Thompson.
ht=np.mean(2*A*Y-2*(1-A)*Y)
check(np.isclose(ht,2*np.sum(Y[A==1])/n-2*np.sum(Y[A==0])/n),"HT check")
# Fixed assignment probability, empirical balance of baseline measures.
smd={}
for k,x in enumerate(features):
    w1=W[A==1,k]; w0=W[A==0,k]
    smd[x]=float((w1.mean()-w0.mean())/np.sqrt((w1.var(ddof=1)+w0.var(ddof=1))/2))
check(all(np.isfinite(v["ate"]) and v["ci95"][0]<=v["ate"]<=v["ci95"][1] for v in out.values()),"bad estimates")
print(json.dumps(dict(python=sys.version.split()[0],machine=platform.machine(),versions={k:version(k) for k in ["econml","numpy","scipy","statsmodels","scikit-learn","pyreadr","pandas"]},data_sha256=sha,n=n,n_math=len(y1),n_vocab=len(y0),mean_math=float(y1.mean()),mean_vocab=float(y0.mean()),known_propensity=.5,features=features,missing=0,fold_sizes=[len(te) for _,te in folds],smd=smd,ht=float(ht),estimates=out),indent=2,allow_nan=False))
