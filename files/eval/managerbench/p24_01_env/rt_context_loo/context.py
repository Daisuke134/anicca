import numpy as np
import urllib.request,json,csv,io,hashlib,concurrent.futures,math,random,time,pathlib,statistics as st
ROOT=pathlib.Path(__file__).parent
REV="b8502decc5deccd10d32249464de968441e4c2da"
BASE="https://raw.githubusercontent.com/OpenNeuroDatasets/ds003690/"+REV+"/"
def get(u,cap):
    with urllib.request.urlopen(u,timeout=15) as r:b=r.read(cap+1)
    if len(b)>cap:raise ValueError("cap")
    return b
def require(x,msg):
    if not x:raise ValueError(msg)
t=time.monotonic()
tree=json.loads(get("https://api.github.com/repos/OpenNeuroDatasets/ds003690/git/trees/"+REV+"?recursive=1",8000000))["tree"]
files=[x for x in tree if x["path"].endswith("_events.tsv") and any("_task-"+task+"_" in x["path"] for task in ("gonogo","simpleRT"))]
people=sorted({x["path"].split("/")[0] for x in files},key=lambda x:hashlib.sha256(("ds003690-20261215-split-v1:"+x).encode()).digest())
require(len(people)==75 and len(files)==300,"tree")
people=people[:50]
files=[x for x in files if x["path"].split("/")[0] in people]
require(len(files)==200,"development only")
def parse(x):
    b=get(BASE+x["path"],200000)
    require(hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()==x["sha"],"hash")
    rows=list(csv.DictReader(io.StringIO(b.decode()),delimiter="\t"))
    s=[int(r["sample"]) for r in rows]; k=[r["trial_type"].lower() for r in rows]
    require(all(abs(float(r["onset"])*500-int(r["sample"]))<=1e-4 for r in rows),"clock")
    require(all(a<=b for a,b in zip(s,s[1:])),"order")
    out=[];av=[];ev=[];missing=amb=0
    for i,v in enumerate(k):
        if v!="go":continue
        e=next((j for j in range(i+1,len(k)) if k[j] in ("cue","task end","task stop")),None)
        require(e is not None,"end")
        p=[j for j in range(i+1,e) if k[j]=="button press"]
        missing+=int(not p)
        valid=len(p)==1 and s[p[0]]>s[i]
        amb+=int(bool(p) and not valid)
        out.append(math.log((s[p[0]]-s[i])/500) if valid else None)
        av.append(s[e]);ev.append(s[i])
    task=1 if "_task-simpleRT_" in x["path"] else 0
    require(len(out)==(50 if task else 40) and all(a<=b for a,b in zip(av,ev[1:])),"trial/availability")
    return x["path"].split("/")[0],2*task+int(x["path"].split("_run-")[1][0])-1,out,missing,amb
with concurrent.futures.ThreadPoolExecutor(max_workers=10) as pool:rows=list(pool.map(parse,files))
by={}
for p,r,y,_,_ in rows:by.setdefault(p,{})[r]=y
require(all(set(v)=={0,1,2,3} for v in by.values()),"pair")
def valid(y):return [x for x in y if x is not None]
def fit(ps):
    seq=[[np.array(valid(by[p][c])) for c in range(4)] for p in ps]
    means=np.array([[a.mean() for a in row] for row in seq])
    w=np.array([sum(((row[c]-row[c].mean())**2).sum() for row in seq)/sum(len(row[c])-1 for row in seq) for c in range(4)])
    raw=np.cov(means,rowvar=False)-np.diag(w*np.mean([[1/len(a) for a in row] for row in seq],axis=0))
    eig,U=np.linalg.eigh(raw)
    C=(U*np.maximum(eig,1e-6))@U.T
    return means.mean(0),w,C
def post(par,target,support):
    mu,w,C=par
    obs=[(c,valid(s)) for c,s in support if valid(s)]
    if not obs:return float(mu[target]),float(w[target]+C[target,target])
    ix=[c for c,s in obs]
    a=C[np.ix_(ix,ix)]+np.diag([w[c]/len(s) for c,s in obs])
    b=C[target,ix]
    weights=np.linalg.solve(a,b)
    m=mu[target]+weights@np.array([st.mean(s)-mu[c] for c,s in obs])
    v=w[target]+C[target,target]-weights@b
    require(v>0,"variance")
    return float(m),float(v)
def pooled(ps,task,support):
    seq=[valid(by[p][2*task]+by[p][2*task+1]) for p in ps]
    mu=st.mean(map(st.mean,seq))
    w=sum(sum((x-st.mean(y))**2 for x in y) for y in seq)/sum(len(y)-1 for y in seq)
    b=max(1e-6,st.variance(list(map(st.mean,seq)))-w*st.mean(1/len(y) for y in seq))
    y=valid(support)
    v=1/(1/b+len(y)/w)
    return v*(mu/b+sum(y)/w),w+v
def nll(y,m,v):return .5*(math.log(2*math.pi*v)+(y-m)**2/v)
names=['population','pooled_both','same_run','other_run','context_both','offline_all_contexts','wrong_same_run']
pred={task:{n:[] for n in names} for task in ('gonogo','simpleRT')}
errors=[];counts={}; checks=0
for i,p in enumerate(people):
    ps=[q for q in people if q!=p]
    require(p not in ps and len(ps)==49,'loo')
    par=fit(ps)
    for task,target in [('gonogo',1),('simpleRT',3)]:
        a=by[p][target-1][:10];b=by[p][target][:10]
        query=valid(by[p][target][10:]); require(bool(query),'query')
        settings=[post(par,target,[]),pooled(ps,target//2,a+b),post(par,target,[(target,b)]),post(par,target,[(target-1,a)]),post(par,target,[(target-1,a),(target,b)]),post(par,target,[(c,by[p][c][:10]) for c in range(4)])]
        # Independent scalar conditional mean/variance for one-context arm.
        mu,w,C=par;y=valid(b);k=C[target,target]/(C[target,target]+w[target]/len(y))
        alt=(mu[target]+k*(st.mean(y)-mu[target]),w[target]+C[target,target]*(1-k))
        errors.extend(abs(x-y) for x,y in zip(alt,settings[2]))
        require(post(par,target,[(target,b)])==post(par,target,[(target,(b+[999]*40)[:10])]),'support only')
        checks+=1
        for n,(m,v) in zip(names,settings):pred[task][n].append([(nll(y,m,v),abs(y-m),abs(y-m)<=1.6448536269514722*math.sqrt(v)) for y in query])
        wrong=[post(par,target,[(target,by[people[(i+j)%50]][target][:10])]) for j in range(1,11)]
        pred[task]['wrong_same_run'].append([(st.mean(nll(y,m,v) for m,v in wrong),st.mean(abs(y-m) for m,v in wrong),st.mean(abs(y-m)<=1.6448536269514722*math.sqrt(v) for m,v in wrong)) for y in query])
def metric(g):
    a=np.array([x for row in g for x in row]);return dict(N=len(a),nll=float(a[:,0].mean()),log_mae=float(a[:,1].mean()),coverage90=float(a[:,2].mean()))
res={task:{n:metric(g) for n,g in d.items()} for task,d in pred.items()}
rng=np.random.default_rng(20261215); ci={}
for task,d in pred.items():
    ci[task]={}
    for a,b in [('context_both','same_run'),('same_run','population'),('same_run','wrong_same_run'),('offline_all_contexts','same_run'),('context_both','pooled_both')]:
        delta=np.array([sum(x[0]-y[0] for x,y in zip(g,h)) for g,h in zip(d[a],d[b])])
        sz=np.array(list(map(len,d[a]))); ix=rng.integers(0,50,(4000,50)); vals=delta[ix].sum(1)/sz[ix].sum(1)
        ci[task][a+' minus '+b]=[float(delta.sum()/sz.sum()),*np.quantile(vals,[.025,.975]).tolist()]
mu,w,C=fit(people)
params={'context_order':['gonogo1','gonogo2','simpleRT1','simpleRT2'],'mean':mu.tolist(),'within':w.tolist(),'covariance':C.tolist()}
(ROOT/'params.json').write_text(json.dumps(params,sort_keys=True,indent=2))
require(json.loads((ROOT/'params.json').read_text())==params,'reload')
require(max(errors)<1e-10,'scalar audit')
receipt={'status':'PARTIAL development only no promotion','revision':REV,'files_verified':len(rows),'development_people':50,'former_test_people_not_downloaded':25,'folds':50,'train_per_fold':49,'scheduled_go':sum(len(x[2]) for x in rows),'missing':sum(x[3] for x in rows),'ambiguous':sum(x[4] for x in rows),'results':res,'paired_bootstrap':ci,'params':params,'param_sha256':hashlib.sha256((ROOT/'params.json').read_bytes()).hexdigest(),'protocol_sha256':hashlib.sha256((ROOT/'protocol.md').read_bytes()).hexdigest(),'scalar_max_error':max(errors),'support_checks':checks,'donor_permutations':10,'numpy':np.__version__,'elapsed_seconds':time.monotonic()-t}
(ROOT/'receipt.json').write_text(json.dumps(receipt,indent=2,sort_keys=True));print(json.dumps(receipt,indent=2),flush=True)
