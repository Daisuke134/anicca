import pathlib,sys, tempfile, hashlib,json,statistics as st,math
from models.manager.product.twin_memory import LocalTwinMemory
ROOT=pathlib.Path(__file__).parent
# Execute only fixed upstream parser and fit/post functions, not old evaluation.
src=(ROOT/'context_upstream.py').read_text()
exec(compile(src.split("names=['population'")[0], 'context_upstream.py','exec'))
def check(ok,msg):
    if not ok: raise RuntimeError(msg)
def subject(i,c): return f"research-{i:03d}-ctx{c}"
def encode(v,c): return json.dumps(dict(ctx=c,log_rt=v),sort_keys=True)
def recall(m,i,c,n):
    a=[json.loads(x) for x in m.recall(subject(i,c),f'"ctx": {c}',limit=n)]
    check(all(x['ctx']==c for x in a),'context mismatch')
    return [x['log_rt'] for x in a]
def metrics(g):
    a=np.array([v for p in g for v in p])
    return dict(N=len(a),nll=float(a[:,0].mean()),log_mae=float(a[:,1].mean()),coverage90=float(a[:,2].mean()))
names=['population','direct10','native10','native5','wrong10']
pred={t:{n:[] for n in names} for t in ['gonogo','simpleRT']}
maxdiff=0.; reload_checks=delete_checks=0; stored=0
with tempfile.TemporaryDirectory(prefix='research-twin-',dir=ROOT) as tmp:
    db=str(pathlib.Path(tmp)/'memory.sqlite')
    m=LocalTwinMemory(db)
    for i,p in enumerate(people):
        for c in [1,3]:
            for v in valid(by[p][c][:10]):
                m.remember(subject(i,c),encode(v,c));stored+=1
    m._conn.close()
    m=LocalTwinMemory(db)
    for i,p in enumerate(people):
        par=fit([q for q in people if q!=p])
        for task,c in [('gonogo',1),('simpleRT',3)]:
            b=valid(by[p][c][:10]); q=valid(by[p][c][10:])
            r10=recall(m,i,c,10);r5=recall(m,i,c,5)
            check(r10==b[::-1] and r5==b[::-1][:5],'readback/support')
            reload_checks+=1
            direct=post(par,c,[(c,b)])
            native=post(par,c,[(c,r10)])
            maxdiff=max(maxdiff,*(abs(a-b) for a,b in zip(direct,native)))
            settings=[post(par,c,[]),direct,native,post(par,c,[(c,r5)])]
            def score(y,a):
                mu,var=a
                return nll(y,mu,var),abs(y-mu),abs(y-mu)<=1.6448536269514722*math.sqrt(var)
            for name,a in zip(names,settings):pred[task][name].append([score(y,a) for y in q])
            wrong=[post(par,c,[(c,recall(m,(i+j)%50,c,10))]) for j in range(1,11)]
            pred[task]['wrong10'].append([tuple(st.mean(z) for z in zip(*(score(y,a) for a in wrong))) for y in q])
    for i,p in enumerate(people):
        for c in [1,3]:
            m.delete(subject(i,c))
            check(m.stats(subject(i,c))['memories']==0 and recall(m,i,c,10)==[],'delete')
            if c==1:check(m.stats(subject(i,3))['memories']==len(valid(by[p][3][:10])),'isolation')
            delete_checks+=1
    m._conn.close()
check(maxdiff<=1e-12,'native parity')
rng=np.random.default_rng(20261215)
ci={}
for task,d in pred.items():
    ci[task]={}
    for a,b in [('native10','population'),('native5','native10'),('native10','wrong10')]:
        delta=np.array([sum(x[0]-y[0] for x,y in zip(g,h)) for g,h in zip(d[a],d[b])])
        sz=np.array(list(map(len,d[a])));ix=rng.integers(0,50,(4000,50))
        ci[task][a+' minus '+b]=[float(delta.sum()/sz.sum()),*np.quantile(delta[ix].sum(1)/sz[ix].sum(1),[.025,.975]).tolist()]
receipt=dict(status='PARTIAL development native retrieval only',data_revision=REV,model_source_revision='8cff7970f65e70c794bfb8a96e31c9026ee25585',upstream_revision='b5bbf4b5c51fbed8ba71fb04e055897b5c0e0448',source_sha256=hashlib.sha256((ROOT/'models/manager/product/twin_memory.py').read_bytes()).hexdigest(),protocol_sha256=hashlib.sha256((ROOT/'protocol.md').read_bytes()).hexdigest(),files_verified=len(rows),people=50,excluded_former_test=25,stored_support_records=stored,reload_checks=reload_checks,delete_checks=delete_checks,parity_max_error=maxdiff,results={t:{n:metrics(g) for n,g in d.items()} for t,d in pred.items()},paired_bootstrap=ci,numpy=np.__version__,elapsed_seconds=time.monotonic()-t)
(ROOT/'receipt.json').write_text(json.dumps(receipt,indent=2,sort_keys=True));print(json.dumps(receipt,indent=2))
