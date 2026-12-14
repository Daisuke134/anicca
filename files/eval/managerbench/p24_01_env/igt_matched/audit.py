import csv,io,zipfile,pathlib,hashlib,json,math,collections
D=pathlib.Path(__file__).resolve().parent
def req(x,msg):
 if not x:raise ValueError(msg)
r=json.loads((D/'receipt.json').read_text()); w=json.loads((D/'weights.json').read_text())
req(hashlib.sha256((D/'weights.json').read_bytes()).hexdigest()==r['weights_sha'],'weights')
req(hashlib.sha256((D/'source.zip').read_bytes()).hexdigest()==r['source_sha'],'source')
z=zipfile.ZipFile(D/'source.zip')
def read(k,n):return list(csv.reader(io.StringIO(z.read(f'IGTdataSteingroever2014/{k}_{n}.csv').decode())))[1:]
prior=w['prior']; M=w['markov']; sums=collections.defaultdict(lambda:[0.,0.,0.]); N=0
for n in (95,100,150):
 for i,(ix,c) in enumerate(zip(read('index',n),read('choice',n))):
  req(c[0]=='Subj_'+ix[0],'identifier alignment')
  if ix[1] not in ['Wood','Steingroever2011']:continue
  a=[int(v)-1 for v in c[1:91]]
  for t in range(20,90):
   past=a[:t];last=past[-1]; h=collections.Counter(past);tc=collections.Counter(v for u,v in zip(past,past[1:]) if u==last);T=sum(tc.values())
   p={'uniform':[.25]*4,'population':prior,'persistence':[.7 if j==last else .1 for j in range(4)],'personal':[(h[j]+4*prior[j])/(t+4) for j in range(4)],'markov':M[last],'personal_markov':[(tc[j]+4*M[last][j])/(T+4) for j in range(4)]}
   X=[1]+[h[j]/t for j in range(4)]+[float(j==last) for j in range(4)]+[past[-5:].count(j)/5 for j in range(4)]+[t/90]
   for k,W in [('intercept',w['I']),('residual',w['W'])]:
    l=[math.log(p['personal_markov'][j])+sum(v*row[j] for v,row in zip(X,W)) for j in range(4)];m=max(l);e=[math.exp(q-m) for q in l];p[k]=[q/sum(e) for q in e]
   y=a[t];N+=1
   for k,pp in p.items():
    req(abs(sum(pp)-1)<1e-12,'normalization'); v=sums[k];v[0]-=math.log(pp[y]);v[1]+=sum((q-(j==y))**2 for j,q in enumerate(pp));v[2]+=max(range(4),key=lambda j:pp[j])==y
errors=[abs(sums[k][i]/N-r['test'][k][name]) for k in sums for i,name in enumerate(['nll','brier','accuracy'])]
req(N==r['trial_counts'][2] and max(errors)<1e-10,'score equality')
out=dict(test_trials=N,model_predictions=N*len(sums),scalar_metrics=len(errors),max_abs_error=max(errors),weight_sha=r['weights_sha'],status='PASS')
(D/'audit.json').write_text(json.dumps(out,indent=2)+'\n');print(out)
