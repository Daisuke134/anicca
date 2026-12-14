import csv,io,zipfile,hashlib,json,pathlib,math,re,time,sys
import numpy as np
D=pathlib.Path(__file__).parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
digest=lambda x:hashlib.sha256(str(x).encode()).hexdigest()
def req(c,m):
 if not c: raise ValueError(m)
req(sha(D/'data.zip')=='bcae8eba9aa2d87c8adda39030f83cce61fcb3ff6b1b144848027174727c91c5','archive')
support=dict(PU1='Wikipedia helps students learn new skills',PU3='Wikipedia is useful in teaching',PEU1='Wikipedia is easy to use',PEU3='Adding or editing Wikipedia is easy',ENJ1='Wikipedia encourages curiosity',Qu1='Wikipedia articles are reliable',Qu5='Trust in Wikipedia editing',SA1='Academic content should be shared openly',SA3='Students should learn online collaboration')
train=dict(Vis1='Wikipedia makes student work visible',Vis2='Wikipedia records contributions easily',Vis3='Cite Wikipedia in academic papers',Im1='Colleagues approve Wikipedia use',Im2='Academia values open educational resource sharing',Im3='Colleagues use Wikipedia',Use1='Use Wikipedia to develop teaching materials',Use2='Use Wikipedia for educational activities with students',Use3='Recommend Wikipedia to students',Use4='Recommend Wikipedia to colleagues',Use5='Allow students to use Wikipedia in courses',Pf1='Contribute to blogs',Pf2='Participate in social networks',Pf3='Publish academic content on open platforms',JR1='University promotes online collaborative environments',JR2='University recognizes online collaboration as teaching merit')
val=dict(BI1='Intend to recommend Wikipedia to colleagues and students',BI2='Intend to use Wikipedia for teaching')
test=dict(Inc1='A best practices guide would help design Wikipedia educational activities',Inc2='Instruction from a colleague would help design Wikipedia educational activities',Inc3='Specific training would help design Wikipedia educational activities',Inc4='Institutional recognition would help design Wikipedia educational activities',Exp1='Consult Wikipedia on topics in my field',Exp2='Consult Wikipedia for other academic topics',Exp3='Consult Wikipedia for personal topics',Exp4='Contribute edits and improvements to Wikipedia',Exp5='Use wikis to work with students')
questions={**train,**val,**test}
req(len(set(support)|set(questions))==len(support)+len(questions),'disjoint support')
req(not(set(train)&set(val) or set(train)&set(test) or set(val)&set(test)),'question split')
with zipfile.ZipFile(D/'data.zip') as z:
 rows=list(csv.DictReader(io.TextIOWrapper(z.open('wiki4HE.csv'),encoding='utf-8-sig'),delimiter=';'))
def v(r,k):
 try:
  x=int(r[k]); return x if 1<=x<=5 else None
 except (ValueError,TypeError): return None
data={}; groups={}
for i,r in enumerate(rows):
 h=[v(r,k) for k in support]; q={k:v(r,k) for k in questions}
 if sum(x is not None for x in h)<5:continue
 data[i]=(h,q); sig=digest(str(h)+str(q));groups.setdefault(sig,[]).append(i)
g=sorted(groups,key=lambda x:digest('wiki4he-v1:'+str(groups[x][0])));n=len(g)
splits=[[i for x in group for i in groups[x]] for group in [g[:int(.6*n)],g[int(.6*n):int(.8*n)],g[int(.8*n):]]]
tr,va,te=splits
req(not(set(tr)&set(va) or set(tr)&set(te) or set(va)&set(te)),'row split')
def cases(us,qs):return [(i,k,int(data[i][1][k]>=4)) for i in us for k in qs if data[i][1][k] is not None]
a,b,c=cases(tr,train),cases(va,val),cases(te,test)
sigmoid=lambda z:1/(1+np.exp(-np.clip(z,-35,35)))
def loss(y,p):
 p=np.clip(p,1e-8,1-1e-8);return -y*np.log(p)-(1-y)*np.log1p(-p)
def metric(y,p):
 p=np.array(p);a=(p>=.5)==y;cf=np.maximum(p,1-p);bins=np.minimum((10*cf).astype(int),9)
 return dict(nll=float(loss(y,p).mean()),brier=float(((p-y)**2).mean()),accuracy=float(a.mean()),ece=float(sum((bins==k).mean()*abs(cf[bins==k].mean()-a[bins==k].mean()) for k in range(10) if (bins==k).any())))
def yy(cs):return np.array([z for i,k,z in cs])
pop=(yy(a).sum()+.5)/(len(a)+1)
rates={k:(sum(z for i,j,z in a if j==k)+.5)/(sum(j==k for i,j,z in a)+1) for k in train}
def words(s):return set(re.findall(r'[a-z]+',s.lower()))-{'the','a','to','in','of','and','for','on','would','my','is'}
tok={k:words(s) for k,s in questions.items()}
vocab=sorted(set().union(*(tok[k] for k in train)))
def lex(k):
 w=np.array([.1+len(tok[k]&tok[j])/max(1,len(tok[k]|tok[j])) for j in train])
 return float(w@np.array(list(rates.values()))/w.sum())
def donor(i):
 return min((j for j in tr if j!=i),key=lambda j:digest('wiki4he-donor:'+str(i)+':'+str(j)))
donors={i:donor(i) for i in tr+va+te}
def hist(i,mode):
 return data[i if mode=='own' else donors[i]][0] if mode!='none' else [None]*len(support)
def feats(i,k,semantic,mode='own'):
 h=hist(i,mode);n=sum(v is not None for v in h)
 x=np.array([(v-3)/2 if v is not None else 0 for v in h])
 miss=np.array([float(v is not None) for v in h]);mean=x.sum()/max(1,n)
 out=[1,*x,*miss,mean,n/len(h)]
 if semantic:
  q=np.array([float(t in tok[k]) for t in vocab]);out.extend([*q,*(q*mean),lex(k)-.5])
 return np.array(out)
def fit(semantic):
 X=np.stack([feats(i,k,semantic) for i,k,z in a]); y=yy(a);w=np.zeros(X.shape[1]);reg=np.array([0]+[.03]*(len(w)-1))
 for _ in range(600):w-=.2*(X.T@(sigmoid(X@w)-y)/len(y)+reg*w)
 return w
w0,w1=fit(False),fit(True)
def stat(cs,mode='own'):
 p=[]
 for i,k,z in cs:
  h=hist(i,mode);p.append((sum(v>=4 for v in h if v is not None)+4*pop)/(sum(v is not None for v in h)+4))
 return dict(uniform=np.full(len(cs),.5),population=np.full(len(cs),pop),personal=np.array(p),retrieval=np.array([lex(k) for i,k,z in cs]),logistic=sigmoid(np.stack([feats(i,k,False,mode) for i,k,z in cs])@w0),semantic=sigmoid(np.stack([feats(i,k,True,mode) for i,k,z in cs])@w1))
def scores(cs,p):return {k:metric(yy(cs),v) for k,v in p.items()}
vp,tp=stat(b),stat(c);vm=scores(b,vp);chosen=min(vm,key=lambda k:vm[k]['nll']);tm=scores(c,tp)
# cross bootstrap resamples both axes; respondent-only also provided
rng=np.random.default_rng(20261214)
def contrast(cs,p,q,cross=True):
 ids=sorted(set(i for i,k,z in cs));keys=sorted(set(k for i,k,z in cs));idx={i:n for n,i in enumerate(ids)};ki={k:n for n,k in enumerate(keys)}
 mat=np.zeros((len(ids),len(keys))); mask=np.zeros_like(mat)
 d=loss(yy(cs),p)-loss(yy(cs),q)
 for (i,k,z),v in zip(cs,d):mat[idx[i],ki[k]]=v;mask[idx[i],ki[k]]=1
 vals=[]
 for _ in range(4000):
  ri=rng.integers(0,len(ids),len(ids));qi=rng.integers(0,len(keys),len(keys)) if cross else np.arange(len(keys))
  den=mask[np.ix_(ri,qi)].sum()
  if den:vals.append(mat[np.ix_(ri,qi)].sum()/den)
 return dict(delta=float(d.mean()),ci95=np.quantile(vals,[.025,.975]).tolist(),draws=len(vals),respondents=len(ids),questions=len(keys))
dono=stat(c,'donor');none=stat(c,'none')
contr={k:contrast(c,tp[chosen],p) for k,p in [('chosen_minus_population',tp['population']),('chosen_minus_personal',tp['personal']),('chosen_minus_donor',dono[chosen]),('chosen_minus_none',none[chosen])]}
err=max(abs(tm[k]['nll']-sum(-math.log(max(1e-8,min(1-1e-8,float(p if z else 1-p)))) for z,p in zip(yy(c),v))/len(c)) for k,v in tp.items())
req(err<1e-12,'independent scoring')
weights=dict(pop=float(pop),rates=rates,vocab=vocab,logistic=w0.tolist(),semantic=w1.tolist(),chosen=chosen)
(D/'weights.json').write_text(json.dumps(weights,sort_keys=True,indent=2)+'\n')
req(json.loads((D/'weights.json').read_text())==weights,'reload')
r=dict(source='UCI 334 CC BY4.0',archive_sha256=sha(D/'data.zip'),protocol_sha256=sha(D/'protocol.md'),code_sha256=sha(D/'wiki4he.py'),weights_sha256=sha(D/'weights.json'),raw=len(rows),eligible=len(data),unique_signatures=n,duplicate_groups=sum(len(x)>1 for x in groups.values()),split=[len(tr),len(va),len(te)],question_split=[len(train),len(val),len(test)],cases=[len(a),len(b),len(c)],support_items=len(support),chosen=chosen,validation=vm,test=tm,donor_test=scores(c,dono),none_test=scores(c,none),cross_contrasts=contr,respondent_only=contrast(c,tp[chosen],dono[chosen],False),independent_nll_error=err,updates=1200,numpy=np.__version__,param_counts=[len(w0),len(w1)],test_positive=int(yy(c).sum()))
(D/'receipt.json').write_text(json.dumps(r,sort_keys=True,indent=2)+'\n')
print('CPU',json.dumps(r),flush=True)
if '--native' not in sys.argv:sys.exit(0)
import mlx.core as mx
from mlx_lm import load
import gc
root=pathlib.Path.home()/'halo-training';adapter=root/'adapters/gemma2-2b-manager-sft-v2'
ash=sha(adapter/'adapters.safetensors');req(ash=='034bda67be209435b40d9b96b417dfd5bbd492b968352db5336c02822d123ba5','adapter sha')
base=root/'hf-clean/hub/models--mlx-community--gemma-2-2b-it/snapshots/dc6514a8ea1e44d4d0add8090093b5e8857ea435'
nva=[i for i in va if all(data[i][1][k] is not None for k in val)][:4]
nve=[i for i in te if all(data[i][1][k] is not None for k in ('Exp1','Exp4','Inc1'))][:8]
nv=cases(nva,val);nt=cases(nve,('Exp1','Exp4','Inc1'));nc=nv+nt;nvn=len(nv)
req(len(nv)==8 and len(nt)==24,'native fixed size')
def native(ap,modes):
 m,t=load(str(base),**({'adapter_path':str(ap)} if ap else {}))
 aa,bb=[t.encode(q,add_special_tokens=False) for q in ('A','B')];req(len(aa)==len(bb)==1 and aa!=bb,'tokens')
 ix=mx.array([aa[0],bb[0]]);out={k:[] for k in modes}
 for n,(i,k,z) in enumerate(nc):
  for mode in modes:
   h=hist(i,mode)
   s='No other survey answers provided.' if mode=='none' else 'Observed answers on 1-5 scale: '+'; '.join(f'{s}: {v}' for s,v in zip(support.values(),h) if v is not None)+'.'
   ps=[]
   for flip in (False,True):
    for rev in (False,True):
     labels=['rating 1 to 3','rating 4 or 5'] if flip else ['rating 4 or 5','rating 1 to 3'];opts=['A: '+labels[0],'B: '+labels[1]]
     if rev:opts=opts[::-1]
     msg='Predict a university faculty respondent’s answer to a survey item. Scale 1 means strongly disagree or never; 5 means strongly agree or always. '+s+' Target item: '+questions[k]+'. Choose one response. '+' '.join(opts)+'. Reply only A or B.'
     prompt=t.apply_chat_template([{'role':'user','content':msg}],tokenize=False,add_generation_prompt=True)
     zz=m(mx.array([t.encode(prompt,add_special_tokens=False)]))[0,-1,:].astype(mx.float32);p=mx.softmax(zz[ix]);mx.eval(p);ps.append(float(p[int(flip)].item()))
   out[mode].append(ps)
  if (n+1)%8==0:print('native progress',bool(ap),n+1,len(nc),flush=True)
 del m,t;gc.collect();mx.clear_cache()
 return {k:np.array(v) for k,v in out.items()}
start=time.perf_counter();bp=native(None,['own']);mp=native(adapter,['own','donor','none'])
pred=stat(nc);pred.update(base=bp['own'].mean(1),**{'manager_'+k:v.mean(1) for k,v in mp.items()})
prior=pred[chosen];alpha=min(np.linspace(0,1,11),key=lambda a:loss(yy(nv),((1-a)*prior+a*pred['manager_own'])[:nvn]).mean());pred['gate']=(1-alpha)*prior+alpha*pred['manager_own']
pval={k:v[:nvn] for k,v in pred.items()};ptest={k:v[nvn:] for k,v in pred.items()}
rob={}
for k,q in [('base',bp['own']),*[(f'manager_{k}',v) for k,v in mp.items()]]:
 q=q[nvn:];rob[k]=dict(label_gap=float(np.abs(q[:,:2]-q[:,[3,2]]).mean()),position_gap=float(np.abs(q[:,::2]-q[:,1::2]).mean()),variant_sd=float(q.std(1).mean()))
nr=dict(source=r['source'],cpu_receipt_sha256=sha(D/'receipt.json'),adapter_sha256=ash,base_snapshot=base.name,native_rows=[len(nva),len(nve)],native_cases=[len(nv),len(nt)],forwards=len(nc)*16,device=str(mx.default_device()),seconds=time.perf_counter()-start,alpha=float(alpha),chosen_prior=chosen,validation=scores(nv,pval),test=scores(nt,ptest),robustness=rob,contrasts={k+'-minus-'+j:contrast(nt,ptest[k],ptest[j]) for k,j in [('manager_own','base'),('manager_own','manager_donor'),('manager_own','manager_none'),('manager_own',chosen),('gate',chosen)]})
(D/'native_receipt.json').write_text(json.dumps(nr,sort_keys=True,indent=2)+'\n')
print('NATIVE',json.dumps(nr),flush=True)
