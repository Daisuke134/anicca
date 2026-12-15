import subprocess,json,hashlib,csv,io,math,pathlib,tempfile,time,urllib.request,concurrent.futures,sys
import numpy as np
from models.manager.product.twin_memory import LocalTwinMemory
ROOT=pathlib.Path(__file__).parent
REV='769186fe1b185fae16437f380bfebd56edf7acd7'
REPO='OpenNeuroDatasets/ds004636'
def check(x,msg):
    if not x: raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
t=time.monotonic()
tree=json.loads(subprocess.check_output(['gh','api','repos/'+REPO+'/git/trees/'+REV+'?recursive=1']))
check(not tree.get('truncated'),'tree truncated')
by={}
for x in sorted(tree['tree'],key=lambda x:x['path']):
    p=x['path']
    if '_task-stroop_' in p and p.endswith('_events.tsv'):by.setdefault(p.split('/')[0],x)
people=sorted(by,key=lambda p:sha(p.encode()))
train0=people[:40];test0=people[60:]
check(len(test0)>10,'test size')
check(not set(train0)&set(test0) and not set(people[40:60])&set(train0+test0),'split')
def fetch(p):
    x=by[p];b=urllib.request.urlopen('https://raw.githubusercontent.com/'+REPO+'/'+REV+'/'+x['path'],timeout=20).read()
    check(hashlib.sha1(('blob '+str(len(b))+'\0').encode()+b).hexdigest()==x['sha'],'blob')
    rows=list(csv.DictReader(io.StringIO(b.decode()),delimiter='\t'))
    ts=[float(r['onset']) for r in rows]
    check(len(rows)>20 and all(a<b for a,b in zip(ts,ts[1:])),'onset')
    check(max(float(r['onset'])+float(r['duration']) for r in rows[:20])<=ts[20]+1e-8,'availability')
    def parse(r):
        try:
            y=float(r['response_time']);c={'congruent':0,'incongruent':1}.get(r['condition'])
            if c is not None and float(r['correct'])==1 and math.isfinite(y) and 0<y<=1.5:return (c,math.log(y))
        except (ValueError,TypeError):pass
    return len(rows),[v for r in rows[:20] if (v:=parse(r)) is not None],[v for r in rows[20:] if (v:=parse(r)) is not None]
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:data=dict(zip(train0+test0,ex.map(fetch,train0+test0)))
train=[p for p in train0 if all(sum(c==j for c,y in data[p][1]+data[p][2])>=2 for j in range(2))]
test=[p for p in test0 if data[p][1] and all(any(c==j for c,y in data[p][2]) for j in range(2))]
check(len(train)>=20 and len(test)>10,'eligible')
# Pooled moments, condition moments, random intercept on condition-demeaned data.
ys=[data[p][1]+data[p][2] for p in train]
def moments(groups):
    means=np.array([np.mean(g) for g in groups]);w=sum(sum((np.array(g)-m)**2) for g,m in zip(groups,means))/sum(len(g)-1 for g in groups)
    return float(means.mean()),float(w),max(1e-6,float(means.var(ddof=1)-w*np.mean([1/len(g) for g in groups])))
mu0,w0,b0=moments([[y for c,y in g] for g in ys])
groups=[[np.array([y for c,y in g if c==j]) for j in range(2)] for g in ys]
means=np.array([[g.mean() for g in gs] for gs in groups]);mu=means.mean(0)
w=np.array([sum(sum((gs[j]-m[j])**2) for gs,m in zip(groups,means))/sum(len(gs[j])-1 for gs in groups) for j in range(2)])
C=np.cov(means.T,ddof=1)-np.diag(w*np.mean([[1/len(g) for g in gs] for gs in groups],axis=0))
e,U=np.linalg.eigh(C);C=(U*np.maximum(e,1e-6))@U.T
# shared intercept estimated by precision-weighted residuals, subtract observation noise
rs=[];noise=[]
for gs in groups:
    precision=np.array([len(gs[j])/w[j] for j in range(2)])
    rs.append(float(precision@np.array([gs[j].mean()-mu[j] for j in range(2)])/precision.sum()))
    noise.append(float(1/precision.sum()))
b=max(1e-6,float(np.var(rs,ddof=1)-np.mean(noise)))
pars=dict(mu0=mu0,w0=w0,b0=b0,mu=mu.tolist(),w=w.tolist(),C=C.tolist(),b=b)
(ROOT/'params.json').write_text(json.dumps(pars,sort_keys=True)+'\n')
check(json.loads((ROOT/'params.json').read_text())==pars,'reload')
def predict(kind,s):
    if kind in ('pooled_pop','pooled_memory'):
        s=[] if kind=='pooled_pop' else s;v=1/(1/b0+len(s)/w0);m=v*(mu0/b0+sum(y for c,y in s)/w0)
        return np.repeat(m,2),np.repeat(w0+v,2)
    if kind=='condition_pop':return mu,w+np.diag(C)
    if kind=='condition_intercept':
        v=1/(1/b+sum(1/w[c] for c,y in s));m=v*sum((y-mu[c])/w[c] for c,y in s)
        return mu+m,w+v
    counts=np.bincount([c for c,y in s],minlength=2) if s else np.zeros(2)
    V=np.linalg.inv(np.linalg.inv(C)+np.diag(counts/w))
    r=np.array([sum(y-mu[j] for c,y in s if c==j)/w[j] for j in range(2)])
    return mu+V@r,w+np.diag(V)
def score(q,pr):
    m,v=pr;cs=np.array([c for c,y in q]);z=np.array([y for c,y in q]);d=z-m[cs];var=v[cs]
    return np.stack([.5*(np.log(2*np.pi*var)+d*d/var),abs(d),abs(d)<=1.6448536269514722*np.sqrt(var)],axis=1)
names=['pooled_pop','condition_pop','pooled_memory','condition_intercept','condition_covariance','wrong']
pred={n:[] for n in names};stored=0;parity=0;deleted=0
with tempfile.TemporaryDirectory(dir=ROOT) as d:
    path=str(pathlib.Path(d)/'memory.sqlite');mem=LocalTwinMemory(path)
    for i,p in enumerate(test):
        for c,y in data[p][1]:mem.remember('research-'+str(i),json.dumps({'ctx':'stroop','c':c,'log_rt':y}));stored+=1
    mem._conn.close();mem=LocalTwinMemory(path)
    def recall(i):return [(v['c'],v['log_rt']) for x in mem.recall('research-'+str(i),'stroop',limit=20) for v in [json.loads(x)]]
    for i,p in enumerate(test):
        s,q=data[p][1:];native=recall(i);check(native==s[::-1],'native')
        pr=predict('condition_covariance',native);direct=predict('condition_covariance',s)
        parity=max(parity,float(np.max(np.abs(np.array(pr)-np.array(direct)))))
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
for a,bn in [('condition_covariance','condition_intercept'),('condition_intercept','pooled_memory'),('condition_covariance','condition_pop'),('condition_covariance','wrong')]:
    ds=np.array([(p[:,0]-q[:,0]).sum() for p,q in zip(pred[a],pred[bn])]);ci[a+' minus '+bn]=[float(ds.sum()/sizes.sum()),*np.quantile(ds[ix].sum(1)/sizes[ix].sum(1),[.025,.975]).tolist()]
receipt=dict(status='PARTIAL development same study previously untouched people; no promotion',revision=REV,source_model_revision='8cff7970f65e70c794bfb8a96e31c9026ee25585',source_model_sha256=sha((ROOT/'models/manager/product/twin_memory.py').read_bytes()),protocol_sha256=sha((ROOT/'protocol.md').read_bytes()),eligible_file_people=len(by),files_verified=len(data),train_people=len(train),test_people=len(test),excluded_train=len(train0)-len(train),excluded_test=len(test0)-len(test),prior_test_untouched=20,scheduled=sum(v[0] for v in data.values()),train_valid=sum(map(len,ys)),test_query_valid=int(sizes.sum()),test_support_valid=stored,deletions=deleted,parity=parity,params=pars,params_sha256=sha((ROOT/'params.json').read_bytes()),results={n:metric(g) for n,g in pred.items()},bootstrap=ci,python=sys.version.split()[0],numpy=np.__version__,elapsed_seconds=time.monotonic()-t)
(ROOT/'receipt.json').write_text(json.dumps(receipt,indent=2,sort_keys=True)+'\n');print(json.dumps(receipt,indent=2))
