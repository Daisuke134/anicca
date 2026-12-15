import csv,hashlib,json,platform
from pathlib import Path
from itertools import product
import numpy as np
from scipy.special import ndtr,logsumexp
P=Path(__file__).parent
def check(ok,msg):
    if not ok:raise ValueError(msg)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
SRC='04f6fbcc24c2d098a0557d898094496799da984a08d2dd83868d05a5e5b1b54f'
PAR='e0604cee94e7fa2b1238b2f852b9ef79dcb6ddc306354acc360319bf4f85b171'
check(sha(P/'data.csv')==SRC,'source hash')
check(sha(P/'params.json')==PAR,'params hash')
p=json.loads((P/'params.json').read_text()); A=np.array(p['transition']); pi=np.array(p['pi'])
bins=np.minimum(5,np.arange(101)*6//101)
def norm(x):return x/x.sum(axis=-1,keepdims=True)
def coarse(p):
    p=np.asarray(p)[...,:101]
    return norm(np.stack([p[...,bins==k].sum(-1) for k in range(6)],axis=-1))
base=coarse(p['base']); prior=coarse(p['zoib']); E=coarse(p['emission'])
w=norm(np.array(p['counts'])[:101]+.5); v=np.arange(101)/100
mu=w@v; sd=max(.015,np.sqrt(w@(v-mu)**2)); c=ndtr(((np.arange(102)-.5)/100-mu)/sd)
g=np.diff(c);g[0]+=c[0];g[-1]+=1-c[-1];gauss=coarse(g)
people={}; rows=0; happy=0
with (P/'data.csv').open() as f:
    for r in csv.DictReader(f):
        rows+=1
        if r['item']!='happy':continue
        i=r['id']; t=int(r['wave']); y=float(r['resp'])
        check(y.is_integer() and 1<=y<=6 and t>=1,'rating/wave')
        a=people.setdefault(i,{})
        check(t not in a,'duplicate')
        a[t]=int(y)-1;happy+=1
check(rows==566136 and len(people)==2783 and happy==94356,'source dimensions')
ids=sorted(i for i in people if len(people[i])>=28)
X=np.array([[v for _,v in sorted(people[i].items())][:28] for i in ids])
S=X[:,:14];Y=X[:,14:];N=len(X)
check(N>100,'eligibility')
# Fixed source probability + support-only categorical update, no refit of shared parameters.
def own(s):return norm(np.bincount(s,minlength=6)+30*base)
def hmm(s,pm,blend):
    e=(1-blend)*E+blend*pm
    a=pi.copy()
    for j,v in enumerate(s):
        if j:a=a@A
        a=norm(a*e[:,v])
    return a@A,e
def forecast(a,e):
    out=[]
    for _ in range(14):out.append(a@e);a=a@A
    return np.array(out)
def joint(a,e,y):
    la=np.log(a); laa=np.log(A);ll=0.
    for v in y:
        z=la+np.log(e[:,v]);l=logsumexp(z);ll+=l
        la=logsumexp((z-l)[:,None]+laa,axis=0)
    return -ll/len(y)
def independent(a,e,y):
    m=np.eye(len(a))
    for v in y:m=m@np.diag(e[:,v])@A
    return -np.log(a@m@np.ones(len(a)))/len(y)
def metrics(q,y,j):
    check(q.shape==(14,6) and np.all(q>0) and np.max(abs(q.sum(1)-1))<1e-12,'pmf')
    cdf=np.cumsum(q,1);lo=(cdf<.05).sum(1);hi=(cdf<.95).sum(1)
    return [-np.log(q[np.arange(14),y]).mean(),j,np.mean(np.sum((q-np.eye(6)[y])**2,1)),np.abs(q@np.arange(6)-y).mean(),np.mean((y>=lo)&(y<=hi)),np.mean(hi-lo)]
scores={}; audits=[]; order_audits=[]
for k,(s,y) in enumerate(zip(S,Y)):
    d=S[(k+1)%N]; o=own(s); od=own(d)
    for name,pm in [('uniform',np.ones(6)/6),('source_zoib',prior),('source_clipped_gaussian',gauss),('own_categorical',o),('donor_categorical',od)]:
        q=np.tile(pm,(14,1)); scores.setdefault(name,[]).append(metrics(q,y,-np.log(pm[y]).mean()))
    for name,h,pm,b in [('state_only_hmm',s,o,0),('own_hmm',s,o,.5),('donor_hmm',d,od,.5)]:
        a,e=hmm(h,pm,b);q=forecast(a,e);j=joint(a,e,y)
        audits.append(abs(j-independent(a,e,y)))
        if k<10:
            total=sum(a[z[0]]*e[z[0],y[0]]*A[z[0],z[1]]*e[z[1],y[1]]*A[z[1],z[2]]*e[z[2],y[2]] for z in product(range(len(a)),repeat=3))
            order_audits.append(abs(-np.log(total)/3-joint(a,e,y[:3])))
        scores.setdefault(name,[]).append(metrics(q,y,j))
check(max(audits+order_audits)<1e-10,'independent joint')
rng=np.random.default_rng(121607); idx=rng.integers(0,N,(4000,N))
contr={}
for a,b in [('source_zoib','source_clipped_gaussian'),('own_categorical','source_zoib'),('own_categorical','donor_categorical'),('own_hmm','state_only_hmm'),('own_hmm','donor_hmm'),('state_only_hmm','own_categorical'),('state_only_hmm','source_zoib')]:
    d=np.array(scores[a])[:,1]-np.array(scores[b])[:,1]
    contr[a+'-'+b]=[float(d.mean()),*np.quantile(d[idx].mean(1),[.025,.975]).tolist()]
receipt={'status':'PARTIAL_PROXY_FROZEN_COARSE_OBSERVED_REPORT_TRANSFER_NO_PROMOTION','source_sha256':SRC,'checkpoint_sha256':PAR,'protocol_sha256':sha(P/'protocol.md'),'code_sha256':sha(Path(__file__)),'source_rows':rows,'happy_rows':happy,'people':len(people),'eligible_people':N,'excluded_people':len(people)-N,'support_reports':14*N,'query_reports':14*N,'target_shared_fit_updates':0,'metrics_order':['marginal_nll','joint_nll_per_report','brier','ordinal_mae','coverage90','interval_width_categories'],'metrics':{k:np.mean(v,0).tolist() for k,v in scores.items()},'contrasts_joint':contr,'max_independent_joint_error':float(max(audits+order_audits)),'independent_checks':len(audits)+len(order_audits),'source_zoib_coarse':prior.tolist(),'source_clipped_coarse':gauss.tolist(),'query_histogram':np.bincount(Y.ravel(),minlength=6).tolist(),'python':platform.python_version(),'numpy':np.__version__,'scipy':__import__('scipy').__version__,'limitations':'Different response scale and report clock; no measurement invariance, missingness, real-time trajectory, original manager lineage, or clinical/causal claim. Complete-case >=28 observed reports; no target tuning; one donor cyclic.'}
(P/'receipt.json').write_text(json.dumps(receipt,indent=2,sort_keys=True)+'\n')
print(json.dumps(receipt))
