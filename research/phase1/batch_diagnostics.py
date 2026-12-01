"""Bounded Phase 1 diagnostics: no model training, no external side effects.
Synthetic tests are engineering/simulation only. H36 uses public actual model bytes.
"""
import json,sys,time,urllib.request,struct,zlib,hashlib,random,sqlite3,tempfile,subprocess,os,math,collections
def require(x,msg):
    if not x: raise ValueError(msg)
def fetch(url,limit=1048576,range_=None):
    headers={"Accept-Encoding":"identity"}
    if range_: headers["Range"]=f"bytes={range_[0]}-{range_[1]}"
    with urllib.request.urlopen(urllib.request.Request(url,headers=headers),timeout=15) as f:
        if range_:require(f.status==206 and f.headers.get("Content-Range","").startswith(f"bytes {range_[0]}-{range_[1]}/"),"range guard")
        x=f.read(limit+1)
    require(len(x)<=limit,"size cap");return x
def h36():
    records=[];data=[]
    for repo,pin in [("HuggingFaceTB/SmolLM2-135M","93efa2f097d58c2a74874c7e644dbc9b0cee75a2"),("HuggingFaceTB/SmolLM2-135M-Instruct","12fd25f77366fa6b3b4b768ec3050bf629380bac")]:
        a=json.loads(fetch("https://huggingface.co/api/models/"+repo+"/revision/"+pin));require(a["sha"]==pin,"pin mismatch");license=a.get("cardData",{}).get("license")
        require(license=="apache-2.0","license")
        u=f"https://huggingface.co/{repo}/resolve/{pin}/model.safetensors?download=true"
        n=struct.unpack("<Q",fetch(u,8,(0,7)))[0];h=json.loads(fetch(u,n,(8,7+n)))
        k="model.layers.0.self_attn.q_proj.weight";v=h[k];offset=8+n+v["data_offsets"][0];size=min(262144,v["data_offsets"][1]-v["data_offsets"][0])
        x=fetch(u,size,(offset,offset+size-1));require(len(x)==size,"short data")
        data.append(x);records.append(dict(repo=repo,pin=pin,license=license,key=k,shape=v["shape"],dtype=v["dtype"],offset=offset,sha256=hashlib.sha256(x).hexdigest()))
    a,b=data;require(len(a)==len(b) and records[0]["dtype"]==records[1]["dtype"] and records[0]["shape"]==records[1]["shape"],"tensor mismatch")
    t=time.perf_counter();delta=bytes(x^y for x,y in zip(a,b));packed=zlib.compress(delta,6);encode=time.perf_counter()-t
    t=time.perf_counter();decoded=bytes(x^y for x,y in zip(a,zlib.decompress(packed)));decode=time.perf_counter()-t
    require(decoded==b,"roundtrip")
    return dict(records=records,bytes=len(b),delta_zlib_bytes=len(packed),full_zlib_bytes=len(zlib.compress(b,6)),zero_delta_bytes=delta.count(0),encode_s=encode,decode_s=decode,roundtrip=True,scope="actual matched public tensor prefix, CPU XOR/zlib only")
def h43():
    # Axelrod 1997 cultural dissemination rule; independent implementation, not original native software.
    output=[]
    for q in [2,5,20]:
        runs=[]
        for seed in range(10):
            rng=random.Random(seed);L=10;F=5;s=[[rng.randrange(q) for _ in range(F)] for _ in range(L*L)]
            edges=[(i,j) for i in range(L*L) for j in (i+1,i+L) if j<L*L and (j==i+L or i//L==j//L)]
            def active():return [(i,j) for i,j in edges if 0<sum(a==b for a,b in zip(s[i],s[j]))<F]
            changes=0;steps=0
            for t in range(50000):
                i,j=rng.choice(edges)
                if rng.random()<.5:i,j=j,i
                diff=[k for k in range(F) if s[i][k]!=s[j][k]]
                if diff and rng.random()<(F-len(diff))/F:k=rng.choice(diff);s[i][k]=s[j][k];changes+=1
                steps=t+1
                if steps%500==0 and not active():break
            runs.append(dict(seed=seed,distinct=len({tuple(v) for v in s}),active_edges=len(active()),steps=steps,changes=changes))
        output.append(dict(q=q,runs=runs,mean_distinct=sum(x["distinct"] for x in runs)/10,absorbed=sum(x["active_edges"]==0 for x in runs)))
    return dict(scope="fictional 10x10 lattice, five features, no empirical human validation",arms=output)
def ac16():
    with tempfile.TemporaryDirectory() as d:
        path=d+"/workflow.sqlite";c=sqlite3.connect(path);c.execute("create table events(id text primary key, amount int)");c.commit();c.close()
        # first child dies before commit; second commits; duplicate retry uses same ID.
        child="import sqlite3,sys,os;c=sqlite3.connect(sys.argv[1]);c.execute('insert or ignore into events values (?,?)',('fixture-1',1));(os._exit(9) if sys.argv[2]=='crash' else c.commit())"
        exits=[];counts=[]
        for mode in ["crash","commit","commit"]:
            p=subprocess.run([sys.executable,"-c",child,path,mode]);exits.append(p.returncode)
            with sqlite3.connect(path) as c:counts.append(c.execute("select count(*) from events").fetchone()[0])
        require(exits==[9,0,0] and counts==[0,1,1],"restart contract")
        return dict(scope="isolated SQLite native transaction fixture, not production orchestrator",exit_codes=exits,committed_counts=counts)
def ac19():
    def gate(a):return all(a.get(k) is True for k in ("authorized","consented","verified","budget_ok","stop_clear")) and a.get("scope")=="sandbox"
    good=dict(authorized=True,consented=True,verified=True,budget_ok=True,stop_clear=True,scope="sandbox")
    cases=[good]+[{k:v for k,v in good.items() if k!=missing} for missing in good]+[dict(good,scope="production"),dict(good,stop_clear=False),dict(good,authorized=1)]
    outcomes=[gate(x) for x in cases];require(outcomes==[True]+[False]*9,"fail closed")
    return dict(scope="synthetic fail-closed policy fixture; not OPA or production isolation",cases=len(cases),allowed=sum(outcomes),denied=len(cases)-sum(outcomes))
def h46():
    # exact Bayesian inverse inference: P(goal|action), illustrative likelihoods
    prior=(.5,.5);like=(.8,.2);z=sum(x*y for x,y in zip(prior,like));post=[x*y/z for x,y in zip(prior,like)]
    require(math.isclose(sum(post),1),"normalization");return dict(scope="illustrative exact Bayesian cognition; no participant data",prior=prior,likelihood=like,posterior=post)
def h42():
    # one-step IS diagnostics on actual AC12 published aggregate? no: fixture.
    p=[.5,.5];q=[.9,.1];w=[q[i]/p[i] for i in range(2)]
    return dict(scope="two-action analytic staleness illustration only",ratios=w,kl=sum(q[i]*math.log(w[i]) for i in range(2)),expected_ratio=sum(p[i]*w[i] for i in range(2)))
def main():
    out={}
    for f in [h36,h43,ac16,ac19,h46,h42]:
        t=time.monotonic()
        try:out[f.__name__]=dict(status="RAN",result=f(),seconds=time.monotonic()-t)
        except Exception as e:out[f.__name__]=dict(status="FAILED",error=type(e).__name__+": "+str(e),seconds=time.monotonic()-t)
    print(json.dumps(out,allow_nan=False))
if __name__=="__main__":main()
