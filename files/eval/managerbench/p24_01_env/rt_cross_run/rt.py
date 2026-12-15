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
files=[x for x in tree if x["path"].endswith("_events.tsv") and "_task-gonogo_" in x["path"]]
people=sorted({x["path"].split("/")[0] for x in files},key=lambda x:hashlib.sha256(("ds003690-20261215-split-v1:"+x).encode()).digest())
require(len(people)==75 and len(files)==150,"tree")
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
    require(len(out)==40 and all(a<=b for a,b in zip(av,ev[1:])),"trial/availability")
    return x["path"].split("/")[0],int(x["path"].split("_run-")[1][0]),out,missing,amb
with concurrent.futures.ThreadPoolExecutor(max_workers=10) as pool:rows=list(pool.map(parse,files))
by={}
for p,r,y,_,_ in rows:by.setdefault(p,{})[r]=y
require(all(set(v)=={1,2} for v in by.values()),"pair")
def valid(y):return [x for x in y if x is not None]
tr=[valid(by[p][1]+by[p][2]) for p in people[:50]]
mu=st.mean(map(st.mean,tr))
within=sum(sum((x-st.mean(y))**2 for x in y) for y in tr)/sum(len(y)-1 for y in tr)
between=max(1e-6,st.variance(list(map(st.mean,tr)))-within*st.mean(1/len(y) for y in tr))
params={"mu":mu,"within":within,"between":between}
(ROOT/"params.json").write_text(json.dumps(params,sort_keys=True))
require(json.loads((ROOT/"params.json").read_text())==params,"reload")
def post(y,unpooled=False):
    y=valid(y)
    if not y:return mu,within+between
    if unpooled:return st.mean(y),within*(1+1/len(y))
    var=1/(1/between+len(y)/within)
    return var*(mu/between+sum(y)/within),within+var
def nll(y,m,v):return .5*(math.log(2*math.pi*v)+(y-m)**2/v)
names=["population","run1_own","run1_wrong","run2_own","combined","run1_unpooled"]
test=people[50:]; pred={n:[] for n in names}; total=0
for i,p in enumerate(test):
    a=by[p][1][:10]; b=by[p][2][:10]; wrong=by[test[(i+1)%len(test)]][1][:10]
    settings=[(mu,within+between),post(a),post(wrong),post(b),post(a+b),post(a,True)]
    query=valid(by[p][2][10:]);total+=len(query)
    for n,(m,v) in zip(names,settings):
        pred[n].append([(y,m,v) for y in query])
def metric(groups):
    a=[x for g in groups for x in g];N=len(a)
    return {"N":N,"nll":sum(nll(*x) for x in a)/N,"log_mae":sum(abs(y-m) for y,m,v in a)/N,"coverage90":sum(abs(y-m)<=1.6448536269514722*math.sqrt(v) for y,m,v in a)/N}
results={n:metric(pred[n]) for n in names}
rng=random.Random(20261215);ci={}
for n in names[1:]:
    ds=[sum(nll(*a)-nll(*b) for a,b in zip(g,h)) for g,h in zip(pred[n],pred["population"])]
    sz=list(map(len,pred[n])); boot=[]
    for _ in range(2000):
        ix=rng.choices(range(25),k=25);boot.append(sum(ds[i] for i in ix)/sum(sz[i] for i in ix))
    boot.sort();ci[n]=[sum(ds)/sum(sz),boot[49],boot[1949]]
# Independent scalar NLL formula from standard Gaussian density, and support-only invariance.
errs=[]
for n in names:
    a=[x for g in pred[n] for x in g]
    alt=st.mean(-math.log(math.exp(-((y-m)/math.sqrt(v))**2/2)/math.sqrt(2*math.pi*v)) for y,m,v in a)
    errs.append(abs(alt-results[n]["nll"]))
require(max(errs)<1e-10,"independent nll")
for p in test:
    seq=by[p][2];require(post(seq[:10])==post((seq[:10]+[999]*30)[:10]),"future invariant")
receipt={"status":"PARTIAL development; conditional raw event latency","revision":REV,"verified_files":len(rows),"scheduled_go":6000,"missing":sum(x[3] for x in rows),"ambiguous":sum(x[4] for x in rows),"train_people":50,"test_people":25,"train_valid":sum(map(len,tr)),"query_valid":total,"params":params,"param_sha256":hashlib.sha256((ROOT/"params.json").read_bytes()).hexdigest(),"results":results,"paired_person_bootstrap_vs_population":ci,"independent_nll_max_error":max(errs),"support_invariance_people":25,"elapsed_seconds":time.monotonic()-t}
(ROOT/"receipt.json").write_text(json.dumps(receipt,indent=2,sort_keys=True))
print(json.dumps(receipt,indent=2),flush=True)
