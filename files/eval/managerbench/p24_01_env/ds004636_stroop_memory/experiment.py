import subprocess,json,hashlib,csv,io,math,pathlib,tempfile,statistics as st,time,urllib.request,concurrent.futures,sys
import numpy as np
from models.manager.product.twin_memory import LocalTwinMemory
ROOT=pathlib.Path(__file__).parent
REV='769186fe1b185fae16437f380bfebd56edf7acd7'
REPO='OpenNeuroDatasets/ds004636'
def check(x,msg):
    if not x: raise ValueError(msg)
def api(path):
    return json.loads(subprocess.check_output(['gh','api','repos/'+REPO+'/'+path]))
def sha(b):return hashlib.sha256(b).hexdigest()
tree=api('git/trees/'+REV+'?recursive=1')
check(not tree.get('truncated'),'truncated tree')
by={}
for x in sorted(tree['tree'],key=lambda x:x['path']):
    p=x['path']
    if '_task-stroop_' in p and p.endswith('_events.tsv'):
        by.setdefault(p.split('/')[0],x)
people=sorted(by,key=lambda p:sha(p.encode()))[:60]
check(len(people)==60,'not enough people')
def fetch(p):
    x=by[p]; url='https://raw.githubusercontent.com/'+REPO+'/'+REV+'/'+x['path']
    b=urllib.request.urlopen(url,timeout=20).read()
    check(hashlib.sha1(('blob '+str(len(b))+'\0').encode()+b).hexdigest()==x['sha'],'blob mismatch')
    rows=list(csv.DictReader(io.StringIO(b.decode()),delimiter='\t'))
    def val(r):
        try:
            y=float(r['response_time'])
            return math.log(y) if float(r['correct'])==1 and math.isfinite(y) and 0<y<=1.5 else None
        except (ValueError,TypeError):return None
    ts=[float(r['onset']) for r in rows]
    check(all(a<b for a,b in zip(ts,ts[1:])),'nonmonotonic')
    check(len(rows)>20 and max(float(r['onset'])+float(r['duration']) for r in rows[:20])<=ts[20]+1e-8,'availability')
    return len(rows),[val(r) for r in rows[:20] if val(r) is not None],[val(r) for r in rows[20:] if val(r) is not None]
t=time.monotonic()
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
    data=dict(zip(people,ex.map(fetch,people)))
train=people[:40];test=people[40:]
check(not set(train)&set(test),'split')
eligible=lambda p:len(data[p][1])>0 and len(data[p][2])>1
excluded_train=sum(not eligible(p) for p in train); excluded_test=sum(not eligible(p) for p in test)
train=[p for p in train if eligible(p)];test=[p for p in test if eligible(p)]
print('excluded',excluded_train,excluded_test,flush=True)
check(len(train)+len(test)>=40 and len(test)>=10,'eligible minimum')
ys=[data[p][1]+data[p][2] for p in train]
means=[st.mean(y) for y in ys];mu=st.mean(means)
within=sum(sum((v-m)**2 for v in y) for y,m in zip(ys,means))/sum(len(y)-1 for y in ys)
between=max(1e-6,st.variance(means)-within*st.mean(1/len(y) for y in ys))
pars={'mu':mu,'within':within,'between':between}
(ROOT/'params.json').write_text(json.dumps(pars,sort_keys=True)+'\n');check(json.loads((ROOT/'params.json').read_text())==pars,'reload')
def post(s):
    v=1/(1/between+len(s)/within)
    m=v*(mu/between+sum(s)/within)
    return m,within+v
def score(y,a):
    m,v=a;return (.5*(math.log(2*math.pi*v)+(y-m)**2/v),abs(y-m),abs(y-m)<=1.6448536269514722*math.sqrt(v))
names=['population','direct','native','wrong']
pred={n:[] for n in names}
parity=0.;stored=0;checks=0;deleted=0
with tempfile.TemporaryDirectory(dir=ROOT) as d:
    path=str(pathlib.Path(d)/'memory.sqlite');m=LocalTwinMemory(path)
    for i,p in enumerate(test):
        for z in data[p][1]:
            m.remember('research-'+str(i),json.dumps({'ctx':'stroop','log_rt':z}));stored+=1
    m._conn.close();m=LocalTwinMemory(path)
    def recall(i):
        return [json.loads(x)['log_rt'] for x in m.recall('research-'+str(i),'stroop',limit=20)]
    for i,p in enumerate(test):
        s=data[p][1];q=data[p][2];native=recall(i);check(native==s[::-1],'native history');checks+=1
        a,b=post(s),post(native);parity=max(parity,*[abs(x-y) for x,y in zip(a,b)])
        for n,par in [('population',post([])),('direct',a),('native',b)]:pred[n].append([score(y,par) for y in q])
        donors=[post(recall((i+j)%len(test))) for j in range(1,11)]
        pred['wrong'].append([tuple(st.mean(x) for x in zip(*(score(y,a) for a in donors))) for y in q])
    for i in range(len(test)):
        m.delete('research-'+str(i));check(recall(i)==[],'deletion');deleted+=1
    m._conn.close()
check(parity<1e-12,'parity')
def metric(g):
    x=np.array([v for p in g for v in p]);return dict(N=len(x),nll=float(x[:,0].mean()),log_mae=float(x[:,1].mean()),coverage90=float(x[:,2].mean()))
rng=np.random.default_rng(20261215);ix=rng.integers(0,len(test),(2000,len(test)));sizes=np.array(list(map(len,pred['native'])))
ci={}
for a,b in [('native','population'),('native','wrong')]:
    ds=np.array([sum(x[0]-y[0] for x,y in zip(p,q)) for p,q in zip(pred[a],pred[b])])
    ci[a+' minus '+b]=[float(ds.sum()/sizes.sum()),*np.quantile(ds[ix].sum(1)/sizes[ix].sum(1),[.025,.975]).tolist()]
receipt=dict(status='PARTIAL held-person new study development; no promotion',revision=REV,source_model_revision='8cff7970f65e70c794bfb8a96e31c9026ee25585',source_model_sha256=sha((ROOT/'models/manager/product/twin_memory.py').read_bytes()),protocol_sha256=sha((ROOT/'protocol.md').read_bytes()),eligible_file_people=len(by),files_verified=len(people),train_people=len(train),test_people=len(test),excluded_train=excluded_train,excluded_test=excluded_test,scheduled=sum(v[0] for v in data.values()),train_valid=sum(map(len,ys)),test_query_valid=sum(len(data[p][2]) for p in test),test_support_valid=stored,readbacks=checks,deletions=deleted,parity=parity,params=pars,params_sha256=sha((ROOT/'params.json').read_bytes()),results={n:metric(g) for n,g in pred.items()},bootstrap=ci,python=sys.version.split()[0],numpy=np.__version__,elapsed_seconds=time.monotonic()-t)
(ROOT/'receipt.json').write_text(json.dumps(receipt,indent=2,sort_keys=True)+'\n');print(json.dumps(receipt,indent=2))
