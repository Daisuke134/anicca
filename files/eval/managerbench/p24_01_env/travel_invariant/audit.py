import csv,zipfile,io,pathlib,json,hashlib,math
D=pathlib.Path(__file__).parent
r=json.loads((D/'receipt.json').read_text());w=json.loads((D/'weights.json').read_text())
def check(x,s):
 if not x:raise ValueError(s)
check(hashlib.sha256((D/'weights.json').read_bytes()).hexdigest()==r['weights_sha256'],'weights')
check(hashlib.sha256((D/'data.zip').read_bytes()).hexdigest()==r['archive_sha256'],'archive')
with zipfile.ZipFile(D/'data.zip') as z:rows=list(csv.DictReader(io.TextIOWrapper(z.open('google_review_ratings.csv'),encoding='utf-8-sig')))
data={}
for row in rows:
 try:v=[float(row['Category '+str(j)]) for j in (3,4,6,23,24)]
 except (TypeError,ValueError):continue
 if not all(math.isfinite(t) and 1<=t<=5 for t in v):continue
 check(row['User'] not in data,'duplicate');data[row['User']]=v
keys=sorted(data,key=lambda k:hashlib.sha256(('travel-v1:'+k).encode()).hexdigest());n=len(keys);tr=keys[:int(.6*n)];va=keys[int(.6*n):int(.8*n)];te=keys[int(.8*n):]
check([len(tr),len(va),len(te)]==r['split'],'split')
p0=(sum(data[k][-1]>=4 for k in tr)+.5)/(len(tr)+1)
def predict(v,quad):
 x=[(t-3)/2 for t in v[:4]];f=[1]+x+([x[i]*x[j] for i in range(4) for j in range(i,4)] if quad else [])
 z=sum(a*b for a,b in zip(f,w['quadratic' if quad else 'linear']))
 return 1/(1+math.exp(-max(-35,min(35,z))))
pred={k:[] for k in ('uniform','population','support_prior','linear','quadratic')}
for k in te:
 v=data[k];q=[.5,p0,(sum(t>=4 for t in v[:4])+2*p0)/6,predict(v,False),predict(v,True)]
 for name,p in zip(pred,q):pred[name].append((int(v[-1]>=4),p))
errs={}
for name,rows in pred.items():
 nll=sum(-math.log(max(1e-8,min(1-1e-8,p if y else 1-p))) for y,p in rows)/len(rows)
 brier=sum((p-y)**2 for y,p in rows)/len(rows)
 errs[name]=max(abs(nll-r['stat_test'][name]['nll']),abs(brier-r['stat_test'][name]['brier']))
check(max(errs.values())<1e-12,'metrics')
out={'status':'PASS','scope':'pure Python independent CPU statistical test scoring, not native replay','test_n':len(te),'model_metrics_checked':10,'max_abs_error':max(errs.values()),'errors':errs}
(D/'audit.json').write_text(json.dumps(out,indent=2,sort_keys=True)+'\n');print(json.dumps(out))
