import csv,hashlib,io,json,math,pathlib,zipfile,collections
D=pathlib.Path(__file__).parent
def check(ok,msg):
 if not ok:raise ValueError(msg)
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
r=json.loads((D/'receipt.json').read_text()); w=json.loads((D/'weights.json').read_text()); x=json.loads((D/'private_eval.json').read_text())
check(sha(D/'weights.json')==r['weights_sha'],'weight')
with zipfile.ZipFile(D/'source.zip') as z:
 with zipfile.ZipFile(io.BytesIO(z.read('student.zip'))) as inner: data=inner.read('student-mat.csv')
check(hashlib.sha256(data).hexdigest()==r['math_sha'],'source')
rows=list(csv.DictReader(io.StringIO(data.decode()),delimiter=';')); y=[int(int(row['G3'])>=10) for row in rows]; check(y==x['labels'],'labels')
def logit(p):
 p=min(1-1e-6,max(1e-6,p));return math.log(p/(1-p))
def sig(z):return 1/(1+math.exp(-z))
err=0; n=0
for i,row in enumerate(rows):
 h=str((int(int(row['G1'])>=10),int(int(row['G2'])>=10))); p=w['prior'][h]; a=x['predictions']['prior_prompt_old'][i]
 z=logit(a)-logit(p); t=w['weights']['residual']; expected=sig(logit(p)+t[0]+t[1]*z)
 check(abs(x['predictions']['prior'][i]-p)<1e-12,'prior')
 err=max(err,abs(expected-x['predictions']['residual'][i]));n+=1
for name,ps in x['predictions'].items():
 q=[min(1-1e-7,max(1e-7,p)) for p in ps]; nn=len(y)
 nll=math.fsum(-math.log(p if yy else 1-p) for p,yy in zip(q,y))/nn
 brier=math.fsum((p-yy)**2 for p,yy in zip(ps,y))/nn
 acc=sum((p>=.5)==bool(yy) for p,yy in zip(ps,y))/nn
 bins=collections.defaultdict(list)
 for p,yy in zip(ps,y):bins[min(9,int(p*10))].append((p,yy))
 ece=sum(abs(math.fsum(p-yy for p,yy in a))/nn for a in bins.values())
 for k,v in [('nll',nll),('brier',brier),('accuracy',acc),('ece',ece)]:
  err=max(err,abs(r['target'][name][k]-v));n+=1
check(err<1e-10,'numeric mismatch')
out={'status':'PASS','label_rows':len(y),'scalar_checks':n,'max_abs_error':err,'source_archive_sha':sha(D/'source.zip'),'weights_sha':sha(D/'weights.json'),'limitations':'Independent Python scoring and offset arithmetic; shared stored predictions, no independent native forward or source training replay.'}
(D/'audit.json').write_text(json.dumps(out,indent=2)+'\n');print(out)

