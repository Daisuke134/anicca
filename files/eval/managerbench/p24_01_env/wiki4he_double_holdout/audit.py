import csv,hashlib,math,json,re,zipfile,io,pathlib
D=pathlib.Path(__file__).parent
R=json.loads((D/'receipt.json').read_text());W=json.loads((D/'weights.json').read_text())
def ck(c,m):
 if not c:raise ValueError(m)
for f,k in [('data.zip','archive_sha256'),('protocol.md','protocol_sha256'),('wiki4he.py','code_sha256'),('weights.json','weights_sha256')]:
 ck(hashlib.sha256((D/f).read_bytes()).hexdigest()==R[k],f)
S='PU1 PU3 PEU1 PEU3 ENJ1 Qu1 Qu5 SA1 SA3'.split()
A='Vis1 Vis2 Vis3 Im1 Im2 Im3 Use1 Use2 Use3 Use4 Use5 Pf1 Pf2 Pf3 JR1 JR2'.split()
B='BI1 BI2'.split();C='Inc1 Inc2 Inc3 Inc4 Exp1 Exp2 Exp3 Exp4 Exp5'.split()
# independently parse fixed mapping from Python source via AST, not executing the training code
import ast
assign={}
for n in ast.parse((D/'wiki4he.py').read_text()).body:
 if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id in ('support','train','val','test'):
  assign[n.targets[0].id]={x.arg:ast.literal_eval(x.value) for x in n.value.keywords}
ck(list(assign['support'])==S and list(assign['train'])==A and list(assign['val'])==B and list(assign['test'])==C,'fixed mappings')
Q={**assign['train'],**assign['val'],**assign['test']}
def score(x):return int(x) if x in ('1','2','3','4','5') else None
def h(x):return hashlib.sha256(x.encode()).hexdigest()
with zipfile.ZipFile(D/'data.zip') as f:rows=list(csv.DictReader(io.StringIO(f.read('wiki4HE.csv').decode('utf-8-sig')),delimiter=';'))
groups={};data={}
for i,row in enumerate(rows):
 s=[score(row[k]) for k in S]; q={k:score(row[k]) for k in A+B+C}
 if sum(x is not None for x in s)<5:continue
 data[i]=(s,q);groups.setdefault(h(str(s)+str(q)),[]).append(i)
o=sorted(groups.values(),key=lambda g:h('wiki4he-v1:'+str(g[0])));n=len(o)
parts=[[i for g in x for i in g] for x in (o[:int(.6*n)],o[int(.6*n):int(.8*n)],o[int(.8*n):])]
ck([len(p) for p in parts]==R['split'],'split sizes')
ck(not(set(parts[0])&set(parts[1]) or set(parts[0])&set(parts[2]) or set(parts[1])&set(parts[2])),'row overlap')
def words(x):return set(re.findall('[a-z]+',x.lower()))-set('the a to in of and for on would my is'.split())
t={k:words(x) for k,x in Q.items()}
def retrieval(k):
 weights=[.1+len(t[k]&t[j])/max(1,len(t[k]|t[j])) for j in A]
 return math.fsum(x*W['rates'][j] for x,j in zip(weights,A))/sum(weights)
def pred(i,k):
 s=data[i][0];x=[(v-3)/2 if v is not None else 0 for v in s];m=[int(v is not None) for v in s];n=sum(m);mean=sum(x)/max(1,n)
 base=[1,*x,*m,mean,n/len(s)];q=[int(w in t[k]) for w in W['vocab']];sem=[*base,*q,*[v*mean for v in q],retrieval(k)-.5]
 sig=lambda x:1/(1+math.exp(-max(-35,min(35,x))))
 return dict(uniform=.5,population=W['pop'],personal=(sum(v>=4 for v in s if v is not None)+4*W['pop'])/(n+4),retrieval=retrieval(k),logistic=sig(math.fsum(a*b for a,b in zip(W['logistic'],base))),semantic=sig(math.fsum(a*b for a,b in zip(W['semantic'],sem))))
err=[];ncase=0;positive=0;per={}
for i in parts[2]:
 for k in C:
  v=data[i][1][k]
  if v is None:continue
  y=int(v>=4);ncase+=1;positive+=y
  for name,p in pred(i,k).items():
   z=min(1-1e-8,max(1e-8,p));per.setdefault(name,[]).append((-math.log(z if y else 1-z),(p-y)**2))
ck(ncase==R['cases'][2] and positive==R['test_positive'],'test labels')
for name,vals in per.items():
 for j,key in enumerate(('nll','brier')):
  val=math.fsum(v[j] for v in vals)/len(vals);err.append(abs(val-R['test'][name][key]))
ck(max(err)<1e-12,'metric mismatch')
out={'status':'PASS','test_cases':ncase,'metrics':len(err),'max_abs_error':max(err),'reload_weights':True,'grouped_exact_signatures':sum(len(x)>1 for x in groups.values())}
(D/'audit.json').write_text(json.dumps(out,indent=2)+'\n');print(out)
