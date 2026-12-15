import pathlib,csv,json,math,hashlib,collections
D=pathlib.Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
w=json.loads((D/'weights.json').read_text()); rec=json.loads((D/'receipt.json').read_text()); mf=json.loads((D/'external-manifest.json').read_text())
def req(ok,msg):
 if not ok:raise ValueError(msg)
req(sha(D/'weights.json')==rec['weights_sha'] and sha(D/'external-manifest.json')==rec['external_manifest_sha'],'digests')
def soft(xs):
 m=max(xs); v=[math.exp(x-m) for x in xs];s=sum(v);return [x/s for x in v]
sums=collections.defaultdict(lambda:[0.,0.,0.]);bins=collections.defaultdict(lambda:[[0.,0.] for _ in range(10)]);n=0
for f in mf:
 p=D/'external'/(f['folder']+'.csv');req(sha(p)==f['sha256'],'raw')
 rows=list(csv.DictReader(p.open()))[:90]; ys=['ABCD'.index(r['decision']) for r in rows];rs=[(float(r['win'])+float(r['lose']))/100 for r in rows]
 q=[[0.]*4 for _ in w['grid']];post=w['mixture'][:]
 for t,(y,r) in enumerate(zip(ys,rs)):
  pp=[soft([v*g[3] for v in qs]) for qs,g in zip(q,w['grid'])]
  adapt=[sum(v*p[j] for v,p in zip(post,pp)) for j in range(4)]
  if t>=20:
   past=ys[:t];last=past[-1];h=collections.Counter(past);tr=collections.Counter(b for a,b in zip(past,past[1:]) if a==last)
   markov=[(tr[j]+4*w['markov'][last][j])/(sum(tr.values())+4) for j in range(4)]
   ev=soft([2*sum(x for a,x in zip(past,rs[:t]) if a==j)/max(h[j],1) for j in range(4)])
   preds={'uniform':[.25]*4,'population':w['prior'],'persistence':[.7 if j==last else .1 for j in range(4)],'personal_markov':markov,'ev':ev,'rw':pp[w['rw_index']],'pvl':pp[w['pvl_index']],'adaptive_pvl':adapt}
   for a in [0,.25,.5,.75,1]:preds[f'hybrid_{a}']=[(1-a)*m+a*z for m,z in zip(markov,adapt)]
   for k,pred in preds.items():
    req(abs(sum(pred)-1)<1e-10,'simplex')
    best=max(range(4),key=lambda j:pred[j]);c=pred[best];ok=best==y;v=sums[k];v[0]-=math.log(max(pred[y],1e-300));v[1]+=sum((x-(j==y))**2 for j,x in enumerate(pred));v[2]+=ok;bn=bins[k][min(int(c*10),9)];bn[0]+=c;bn[1]+=ok
   n+=1
  post=[v*p[y] for v,p in zip(post,pp)];s=sum(post);post=[v/s for v in post]
  for qs,(a,alpha,lam,beta) in zip(q,w['grid']):
   u=r**alpha if r>=0 else -lam*abs(r)**alpha;qs[y]+=a*(u-qs[y])
errs=[]
for k,v in sums.items():
 vals=[x/n for x in v]+[sum(abs(a-b) for a,b in bins[k])/n]
 errs.extend(abs(x-rec['metrics'][k][name]) for x,name in zip(vals,['nll','brier','accuracy','ece']))
req(n==rec['trials'] and max(errs)<1e-9,'metric mismatch')
out={'trials':n,'predictions':n*len(sums),'metrics':len(errs),'max_abs_error':max(errs),'status':'PASS','weights_sha':sha(D/'weights.json')}
(D/'audit.json').write_text(json.dumps(out,indent=2)+'\n');print(out)
