import urllib.request,json,csv,io,hashlib,concurrent.futures,math,random,time,pathlib,statistics
ROOT=pathlib.Path(__file__).parent
REV="b8502decc5deccd10d32249464de968441e4c2da"
BASE="https://raw.githubusercontent.com/OpenNeuroDatasets/ds003690/"+REV+"/"
API="https://api.github.com/repos/OpenNeuroDatasets/ds003690/git/trees/"+REV+"?recursive=1"
def get(u,limit):
    with urllib.request.urlopen(u,timeout=15) as r:
        b=r.read(limit+1)
    if len(b)>limit:raise ValueError("byte cap")
    return b
tree=json.loads(get(API,8_000_000))["tree"]
files=[x for x in tree if x["path"].endswith("_events.tsv") and "_task-gonogo_" in x["path"]]
people=sorted(set(x["path"].split("/")[0] for x in files),key=lambda x:hashlib.sha256(("ds003690-20261215-split-v1:"+x).encode()).digest())
if len(people)!=75 or len(files)!=150:raise ValueError("unexpected tree")
train=set(people[:50]); test=set(people[50:])
assert not train&test
def parse(x):
    b=get(BASE+x["path"],200_000)
    blob=hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
    if blob!=x["sha"]:raise ValueError("blob mismatch")
    rows=list(csv.DictReader(io.StringIO(b.decode()),delimiter="\t"))
    samples=[int(r["sample"]) for r in rows]; kinds=[r["trial_type"].lower() for r in rows]
    if any(abs(float(r["onset"])*500-int(r["sample"]))>1e-4 for r in rows):raise ValueError("clock mismatch")
    if any(a>b for a,b in zip(samples,samples[1:])):raise ValueError("clock order")
    y=[]; avail=[]; events=[]; mult=0
    for i,k in enumerate(kinds):
        if k!="go":continue
        end=next((j for j in range(i+1,len(kinds)) if kinds[j] in ("cue","task end","task stop")),None)
        if end is None:raise ValueError("missing observation endpoint")
        # Match previous event diagnostic, not author's official scorer.
        press=[j for j in range(i+1,end) if kinds[j]=="button press"]
        y.append(int(not press)); events.append(samples[i]);avail.append(samples[end]);mult+=int(len(press)>1)
    if len(y)!=40:raise ValueError("not 40 scheduled go trials")
    if any(a>b for a,b in zip(avail,events[1:])):raise ValueError("future label leakage")
    return x["path"].split("/")[0],int(x["path"].split("_run-")[1][0]),y,len(b),mult
t0=time.monotonic()
out=[]; errors={}
with concurrent.futures.ThreadPoolExecutor(max_workers=10) as pool:
    jobs={pool.submit(parse,x):x for x in files}
    for f in concurrent.futures.as_completed(jobs):
        try:out.append(f.result())
        except Exception as e: errors[type(e).__name__+":"+str(e).split(":",1)[0]]=errors.get(type(e).__name__+":"+str(e).split(":",1)[0],0)+1
print("ACQUISITION",len(out),len(files),errors,"elapsed",time.monotonic()-t0,flush=True)
# fail closed for incomplete pairs, do not silently select rows after outcome.
by={}
for p,r,y,b,m in out:by.setdefault(p,{})[r]=y
if len(out)!=150 or any(set(v)!={1,2} for v in by.values()):
    print("BLOCKED incomplete acquisition; no fitting",flush=True)
    ROOT.joinpath("cohort_receipt.json").write_text(json.dumps({"revision":REV,"verified_files":len(out),"expected":150,"errors":errors,"status":"BLOCKED"}))
    raise SystemExit(2)
tr=[by[p][r] for p in people if p in train for r in (1,2)]
te=[by[p][r] for p in people if p in test for r in (1,2)]
n=sum(map(len,tr)); k=sum(map(sum,tr)); p0=(k+1)/(n+2)
def lb(a,b):return math.lgamma(a)+math.lgamma(b)-math.lgamma(a+b)
def score(kappa):
    a=kappa*p0;b=kappa*(1-p0)
    # Marginal likelihood of 80 trials/person; assumes exchangeability.
    return sum(lb(a+sum(by[p][1])+sum(by[p][2]),b+80-sum(by[p][1])-sum(by[p][2]))-lb(a,b) for p in people if p in train)
grid=[1,2,5,10,20,50,100,200,500]; strength=max(grid,key=score)
T=[[1.,1.],[1.,1.]]
for seq in tr:
    for a,b in zip(seq,seq[1:]):T[a][b]+=1
T=[row[1]/sum(row) for row in T]
models=["Population","Beta20","EmpiricalBayes","Markov20"]
def predict(seq,model):
    out=[];cnt=0;trans=[[0,0],[0,0]]
    for i,y in enumerate(seq):
        if model=="Population":p=p0
        elif model=="Markov20" and i:
            row=trans[seq[i-1]];p=(row[1]+20*T[seq[i-1]])/(sum(row)+20)
        else:
            s=strength if model=="EmpiricalBayes" else 20
            p=(cnt+s*p0)/(i+s)
        if i>=10:out.append((p,y))
        cnt+=y
        if i:trans[seq[i-1]][y]+=1
    return out
def nll(p,y):return -math.log(p if y else 1-p)
def metric(rows):
    N=len(rows); K=sum(y for p,y in rows)
    # tie-aware average precision
    groups={}
    for p,y in rows:groups.setdefault(p,[0,0]);groups[p][0]+=y;groups[p][1]+=1
    tp=0;den=0;ap=0.
    for p,(a,b) in sorted(groups.items(),reverse=True):
        tp+=a;den+=b
        if K:ap+=a/K*tp/den
    return {"N":N,"events":K,"nll":sum(nll(p,y) for p,y in rows)/N,"brier":sum((p-y)**2 for p,y in rows)/N,"expected_events":sum(p for p,y in rows),"ap":ap if K else None}
pred={m:[predict(s,m) for s in te] for m in models}
results={m:metric([x for a in pred[m] for x in a]) for m in models}
rng=random.Random(20261215); ci={}
for m in models[1:]:
    # 2 runs/person pooled; participant bootstrap not per-trial bootstrap
    deltas=[sum(nll(*a)-nll(*b) for a,b in zip(pred[m][2*i]+pred[m][2*i+1],pred["Population"][2*i]+pred["Population"][2*i+1]))/60 for i in range(25)]
    boot=sorted(sum(rng.choice(deltas) for _ in deltas)/25 for _ in range(2000))
    ci[m]=[statistics.mean(deltas),boot[49],boot[1949]]
params={"population":p0,"empirical_bayes_strength":strength,"transition_miss":T}
receipt={"status":"PARTIAL development; non-official labels","revision":REV,"verified_files":len(out),"downloaded_bytes":sum(r[3] for r in out),"duplicate_press_trials":sum(r[4] for r in out),"train_people":50,"test_people":25,"train_trials":n,"train_omissions":k,"train_people_with_omissions":sum(sum(by[p][1])+sum(by[p][2])>0 for p in train),"support_trials_per_run":10,"parameters":params,"results":results,"paired_person_bootstrap_delta_vs_population":ci,"elapsed_s":time.monotonic()-t0,"no_model_promotion":True}
ROOT.joinpath("cohort_params.json").write_text(json.dumps(params,sort_keys=True))
receipt["param_sha256"]=hashlib.sha256(ROOT.joinpath("cohort_params.json").read_bytes()).hexdigest()
if json.loads(ROOT.joinpath("cohort_params.json").read_text())!=params:raise ValueError("reload mismatch")
ROOT.joinpath("cohort_receipt.json").write_text(json.dumps(receipt,indent=2,sort_keys=True))
print(json.dumps(receipt,indent=2),flush=True)

