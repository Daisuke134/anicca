import subprocess,json,hashlib,csv,io,math,pathlib,tempfile,time,urllib.request,concurrent.futures,sys
import numpy as np
from models.manager.product.twin_memory import LocalTwinMemory
ROOT=pathlib.Path(__file__).parent
REV='e73b13625b539d0fd493b180311b82fac81f8f5d'
REPO='OpenNeuroDatasets/ds003465'
def check(x,msg):
    if not x: raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
t=time.monotonic()
pbytes=(ROOT/'params.json').read_bytes()
check(sha(pbytes)=='95a113fa8a46cb57032f9b343518611ad070cbd9f56800f671d50642466352db','params hash')
pars=json.loads(pbytes)
mu0,w0,b0,b=[pars[k] for k in ('mu0','w0','b0','b')]
mu,w,C=[np.array(pars[k]) for k in ('mu','w','C')]
# Reuse exact frozen predictor and scorer, without importing training side effects.
prior=(ROOT/'prior.py').read_text()
exec(prior[prior.index('def predict('):prior.index("names=['pooled_pop'")])
tree=json.loads(subprocess.check_output(['gh','api','repos/'+REPO+'/git/trees/'+REV+'?recursive=1']))
check(not tree.get('truncated'),'tree truncated')
by={}
for x in sorted(tree['tree'],key=lambda x:x['path']):
    p=x['path']
    if p.startswith('sub-') and '_task-Stroop_' in p and p.endswith('_events.tsv'):by.setdefault(p.split('/')[0],x)
people=sorted(by)
def fetch(p):
    x=by[p]; raw=urllib.request.urlopen('https://raw.githubusercontent.com/'+REPO+'/'+REV+'/'+x['path'],timeout=20).read()
    check(hashlib.sha1(('blob '+str(len(raw))+'\0').encode()+raw).hexdigest()==x['sha'],'blob')
    rows=list(csv.DictReader(io.StringIO(raw.decode()),delimiter='\t'))
    ts=[float(r['onset']) for r in rows]
    def rt(r):
        try:
            y=float(r['response_time'])
            return y if math.isfinite(y) and y>0 else 0.
        except (ValueError,TypeError):return 0.
    def parse(r):
        y=rt(r);c={'Con':0,'InCon':1}.get(r['trial_type'])
        return (c,math.log(y)) if c is not None and r['response_accuracy']=='1' and 0<y<=1.5 else None
    s=[v for r in rows[:20] if (v:=parse(r)) is not None]; q=[v for r in rows[20:] if (v:=parse(r)) is not None]
    eligible=len(rows)>20 and all(a<b for a,b in zip(ts,ts[1:])) and max(float(r['onset'])+max(float(r['duration']),rt(r)) for r in rows[:20])<=ts[20]+1e-8
    eligible=eligible and bool(s) and all(any(c==j for c,y in q) for j in range(2))
    return len(rows),s,q,eligible
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:data=dict(zip(people,ex.map(fetch,people)))
test=[p for p in people if data[p][3]]
check(len(test)>10,'eligible')
names=['pooled_pop','condition_pop','pooled_memory','condition_intercept','condition_covariance','wrong']
pred={n:[] for n in names};stored=0;parity=0;deleted=0
with tempfile.TemporaryDirectory(dir=ROOT) as d:
    path=str(pathlib.Path(d)/'memory.sqlite');mem=LocalTwinMemory(path)
    for i,p in enumerate(test):
        for c,y in data[p][1]:mem.remember('research-'+str(i),json.dumps({'ctx':'stroop','c':c,'log_rt':y}));stored+=1
    mem._conn.close();mem=LocalTwinMemory(path)
    def recall(i):return [(v['c'],v['log_rt']) for x in mem.recall('research-'+str(i),'stroop',limit=20) for v in [json.loads(x)]]
    for i,p in enumerate(test):
        s,q=data[p][1:3];native=recall(i);check(native==s[::-1],'native')
        parity=max(parity,float(np.max(np.abs(np.array(predict('condition_covariance',native))-np.array(predict('condition_covariance',s))))))
        for n in names[:-1]:pred[n].append(score(q,predict(n,native)))
        pred['wrong'].append(np.mean([score(q,predict('condition_covariance',recall((i+j)%len(test)))) for j in range(1,11)],axis=0))
    for i in range(len(test)):
        mem.delete('research-'+str(i));check(not recall(i),'delete');deleted+=1
    mem._conn.close()
check(parity<1e-12,'parity')
def metric(g):
    a=np.concatenate(g);return dict(N=len(a),nll=float(a[:,0].mean()),log_mae=float(a[:,1].mean()),coverage90=float(a[:,2].mean()))
rng=np.random.default_rng(20261215);ix=rng.integers(0,len(test),(4000,len(test)));sizes=np.array(list(map(len,pred['condition_covariance'])))
ci={}
for a,bn in [('condition_covariance','condition_intercept'),('condition_intercept','pooled_memory'),('condition_covariance','condition_pop'),('condition_covariance','wrong'),('condition_intercept','condition_pop')]:
    ds=np.array([(p[:,0]-q[:,0]).sum() for p,q in zip(pred[a],pred[bn])]);ci[a+' minus '+bn]=[float(ds.sum()/sizes.sum()),*np.quantile(ds[ix].sum(1)/sizes[ix].sum(1),[.025,.975]).tolist()]
receipt=dict(status='PARTIAL frozen cross-study spoken vs manual, no promotion',revision=REV,source_predictor_revision='bee768f6de008c1fcbdc8baef358fd71d766e9bf',source_predictor_sha256=sha((ROOT/'prior.py').read_bytes()),source_params_sha256=sha(pbytes),source_model_sha256=sha((ROOT/'models/manager/product/twin_memory.py').read_bytes()),protocol_sha256=sha((ROOT/'protocol.md').read_bytes()),files_verified=len(data),test_people=len(test),excluded_test=len(people)-len(test),scheduled=sum(v[0] for v in data.values()),test_query_valid=int(sizes.sum()),test_support_valid=stored,deletions=deleted,parity=parity,results={n:metric(g) for n,g in pred.items()},bootstrap=ci,python=sys.version.split()[0],numpy=np.__version__,elapsed_seconds=time.monotonic()-t)
check(sha((ROOT/'params.json').read_bytes())==sha(pbytes),'frozen changed')
(ROOT/'receipt.json').write_text(json.dumps(receipt,indent=2,sort_keys=True)+'\n');print(json.dumps(receipt,indent=2))
