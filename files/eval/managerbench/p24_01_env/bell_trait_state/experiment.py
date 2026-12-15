import xml.etree.ElementTree as E, zipfile, hashlib, json, math, sys, platform
from collections import defaultdict,Counter
from pathlib import Path
import numpy as np
import scipy
from scipy.optimize import minimize
def require(v,msg):
    if not v: raise ValueError(msg)
p=Path(sys.argv[1] if len(sys.argv)>1 else 'data.xlsx')
sha=hashlib.sha256(p.read_bytes()).hexdigest()
require(sha=='a2c2d65516dfbdcc71b0cf551f3624e2c5b2377a03abcea6d74d48b117e50bec','source hash')
ns={'x':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
with zipfile.ZipFile(p) as z:
    ss=[''.join(x.itertext()) for x in E.fromstring(z.read('xl/sharedStrings.xml'))]
    rows=E.fromstring(z.read('xl/worksheets/sheet3.xml')).findall('.//x:row',ns)
def cell(r,col):
    c=next((c for c in r if c.get('r')==col+r.get('r')),None)
    if c is None:return None
    v=c.find('x:v',ns)
    if v is None:return None
    return ss[int(v.text)] if c.get('t')=='s' else v.text
require([cell(rows[0],c) for c in 'ABCDGH']==['Subject','Session','Trial type','Congruency','Test trial accuracy','Test trial RT (ms)'],'header')
ids=sorted({cell(r,'A') for r in rows[1:] if cell(r,'C')=='Test'},key=lambda s:hashlib.sha256(('bell-trait-v1:'+s).encode()).hexdigest())
require(len(ids)==29,'participant count')
trainids,testids=ids[:20],ids[20:]
require(not set(trainids)&set(testids),'overlap')
def collect(selected):
    out=defaultdict(list); counts=Counter(); per=Counter()
    for r in rows[1:]:
        if cell(r,'A') not in selected or cell(r,'C')!='Test':continue
        u=cell(r,'A'); t=int(cell(r,'B')); require(t in range(1,7),'session')
        a=cell(r,'G'); counts['test']+=1; per[u,t]+=1
        require(cell(r,'D') in ('Congruent','Incongruent'),'stimulus')
        if a not in ('0','1'):counts['unknown_accuracy']+=1;continue
        counts['correct' if a=='1' else 'incorrect']+=1
        if a!='1':continue
        try: v=float(cell(r,'H'))
        except (ValueError,TypeError):counts['invalid_rt']+=1;continue
        if not math.isfinite(v) or v<=0:counts['invalid_rt']+=1;continue
        out[u,t].append(math.log(v/1000));counts['valid']+=1
    require(all(per[u,t]==96 for u in selected for t in range(1,7)),'trial count')
    require(all(len(out[u,t])>=20 for u in selected for t in range(1,7)),'min valid')
    return np.array([[np.mean(out[u,t]) for t in range(1,7)] for u in selected]),dict(counts)
train,ct=collect(trainids)
mu=train.mean(0); residual=train-mu
dt=np.abs(np.subtract.outer([0,1,168,169,336,337],[0,1,168,169,336,337]))
def cov(v,kind):
    v=np.exp(v)
    return v[0]*np.ones((6,6))+v[1]*np.eye(6)+(v[2]*np.exp(-dt/v[3]) if kind=='ou' else 0)
def objective(v,kind):
    k=cov(v,kind); sign,logdet=np.linalg.slogdet(k)
    return .5*(len(train)*logdet+np.sum(residual*np.linalg.solve(k,residual.T).T))
params={'mu':mu.tolist()}
for kind in ['static','ou']:
    start=np.log([.01,.01]+([.01,24] if kind=='ou' else []))
    bounds=[(-14,1),(-14,1)]+([(-14,1),(math.log(.1),math.log(1000))] if kind=='ou' else [])
    fit=minimize(objective,start,args=(kind,),method='L-BFGS-B',bounds=bounds,options={'maxiter':1000,'ftol':1e-12})
    require(fit.success,kind+' fit '+str(fit.message));params[kind]=fit.x.tolist()
    params[kind+'_objective']=float(fit.fun)
last=train[:,3,None]-mu[3]+mu[4:]
params['last_var']=np.mean((train[:,4:]-last)**2,0).tolist()
Path('params.json').write_text(json.dumps(params,sort_keys=True,indent=2)+'\n')
params=json.loads(Path('params.json').read_text()); mu=np.array(params['mu'])
# Test outcomes are first collected after the fitted checkpoint is serialized.
test,ce=collect(testids); support=test[:,:4]; y=test[:,4:]
def predict(kind,history=None):
    k=cov(params[kind],kind)
    if history is None:return np.broadcast_to(mu[4:],y.shape),k[4:,4:]
    w=np.linalg.solve(k[:4,:4],k[:4,4:]); return mu[4:]+(history-mu[:4])@w,k[4:,4:]-k[4:,:4]@w
pred={'population':predict('static'),'own_static':predict('static',support),'own_ou':predict('ou',support),'wrong_ou':predict('ou',np.roll(support,1,axis=0)),'last_residual':(mu[4:]+support[:,3,None]-mu[3],np.diag(params['last_var']))}
metrics={}; losses={}
for name,(m,k) in pred.items():
    var=np.diag(k); err=y-m
    require(np.all(var>0) and np.all(np.isfinite(m)),'finite')
    loss=.5*(np.log(2*np.pi*var)+err**2/var)
    scalar=np.array([[.5*math.log(2*math.pi*var[j])+.5*float(err[i,j])**2/var[j] for j in range(2)] for i in range(len(y))])
    require(np.max(np.abs(loss-scalar))<1e-12,'independent score')
    joint=.5*(2*math.log(2*math.pi)+np.linalg.slogdet(k)[1]+np.sum(err*np.linalg.solve(k,err.T).T,axis=1))
    losses[name]=loss.mean(1)
    metrics[name]={'nll':float(loss.mean()),'joint_nll_per_session':float(joint.mean()/2),'mae':float(abs(err).mean()),'coverage90':float((abs(err)<=1.64485362695147*np.sqrt(var)).mean())}
# Changing future observations cannot affect the prediction, given same support.
for kind in ['static','ou']:
    a=predict(kind,support)[0]; altered=test.copy();altered[:,4:]+=100
    require(np.array_equal(a,predict(kind,altered[:,:4])[0]),'future leakage')
rng=np.random.default_rng(20261216); inds=rng.integers(0,len(y),(4000,len(y)))
contrasts={}
for b in ['population','own_static','wrong_ou','last_residual']:
    d=losses['own_ou']-losses[b]; contrasts[b]={'delta':float(d.mean()),'ci95':np.quantile(d[inds].mean(1),[.025,.975]).tolist()}
receipt={'source_sha256':sha,'params_sha256':hashlib.sha256(Path('params.json').read_bytes()).hexdigest(),'python':platform.python_version(),'numpy':np.__version__,'scipy':scipy.__version__,'train_people':len(train),'test_people':len(test),'train_counts':ct,'test_counts':ce,'query_sessions':int(y.size),'metrics':metrics,'contrasts':contrasts,'fitted_variance_and_scale':{k:np.exp(params[k]).tolist() for k in ['static','ou']},'fit_objective':{k:params[k+'_objective'] for k in ['static','ou']},'no_promotion':True}
Path('receipt.json').write_text(json.dumps(receipt,sort_keys=True,indent=2)+'\n')
print(json.dumps(receipt,indent=2))
