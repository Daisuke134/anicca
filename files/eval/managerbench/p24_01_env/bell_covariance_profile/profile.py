import hashlib,json,math,sys,platform
from pathlib import Path
import numpy as np
from scipy.optimize import minimize
from scipy.linalg import solve_triangular
# Reuse pinned parser and original split, executing only through training collection.
prior_path=Path("prior.py")
src=prior_path.read_text()
marker="train,ct=collect(trainids)"
if src.count(marker)!=1: raise ValueError("parser marker")
sys.argv=["prior.py","bell.xlsx"]
exec(compile(src.split(marker)[0]+marker,"pinned_train_parser","exec"))
frozen=json.loads(Path("params.json").read_text())
if hashlib.sha256(Path("params.json").read_bytes()).hexdigest()!="27585bb571e8fc90b7163c56f0bcd1a36208147260b20eae7cc1f98c80a27420": raise ValueError("parameter hash")
mu=train.mean(0); residual=train-mu
if not np.allclose(mu,frozen["mu"],rtol=0,atol=1e-12): raise ValueError("mean mismatch")
time=np.array([0,1,168,169,336,337]); dt=np.abs(time[:,None]-time)
n=len(train)
def kernel(logvars,tau):
    a,b,c=np.exp(logvars)
    return a+b*np.eye(6)+c*np.exp(-dt/tau)
def loss(logvars,tau):
    K=kernel(logvars,tau)
    L=np.linalg.cholesky(K)
    z=solve_triangular(L,residual.T,lower=True)
    return float(n*np.log(np.diag(L)).sum()+.5*np.sum(z*z))
def audit(logvars,tau):
    K=kernel(logvars,tau); ev,U=np.linalg.eigh(K)
    alt=.5*(n*np.log(ev).sum()+np.sum((residual@U)**2/ev))
    return abs(alt-loss(logvars,tau))
def corr(K):
    Q=K[4:,4:]-K[4:,:4]@np.linalg.solve(K[:4,:4],K[:4,4:])
    return float(Q[0,1]/np.sqrt(Q[0,0]*Q[1,1]))
taus=[.1,1,6,24,72,168,336,672,1000,2000,5000,10000,100000]
out=[]
for tau in taus:
    fits=[minimize(loss,np.log(s),args=(tau,),method="L-BFGS-B",bounds=[(-14,1)]*3,options={"maxiter":1000,"ftol":1e-12}) for s in [[.01,.001,.005],[.005,.002,.01],[.015,.002,.0001]]]
    ok=[f for f in fits if f.success]
    if not ok: raise ValueError("fit failed")
    f=min(ok,key=lambda f:f.fun)
    er=audit(f.x,tau)
    if er>1e-8: raise ValueError("independent objective")
    out.append({"tau_hours":tau,"objective":float(f.fun),"variances":np.exp(f.x).tolist(),"future_correlation":corr(kernel(f.x,tau)),"audit_error":float(er),"converged_starts":len(ok)})
best=min(a["objective"] for a in out)
for a in out:a["deviance_from_grid_best"]=2*(a["objective"]-best)
old=np.array(frozen["ou"])
old_obj=loss(old[:3],np.exp(old[3]))
if abs(old_obj-frozen["ou_objective"])>1e-8: raise ValueError("frozen objective mismatch")
receipt={"scope":"train-only profile; no test outcome collection or scoring; no new independent data","source_sha256":sha,"prior_code_sha256":hashlib.sha256(prior_path.read_bytes()).hexdigest(),"prior_params_sha256":hashlib.sha256(Path("params.json").read_bytes()).hexdigest(),"train_people":n,"train_counts":ct,"frozen_objective_recomputed":old_obj,"grid":out,"best_grid_tau_hours":min(out,key=lambda a:a["objective"])["tau_hours"],"python":platform.python_version(),"numpy":np.__version__,"scipy":scipy.__version__,"promotion":False}
Path("profile.json").write_text(json.dumps(receipt,sort_keys=True,indent=2)+"\n")
print(json.dumps(receipt,sort_keys=True))

