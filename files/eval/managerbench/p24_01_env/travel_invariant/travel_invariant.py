import csv,io,zipfile,hashlib,json,pathlib,math,time,gc
import numpy as np
import mlx.core as mx
from mlx_lm import load
D=pathlib.Path(__file__).parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def req(c,m):
 if not c:raise ValueError(m)
req(sha(D/'data.zip')=='c890455761587b79920a33536d03db5eb35fa0233ce797f967f070b9d5e4b178','archive')
def digest(s):return hashlib.sha256(s.encode()).hexdigest()
with zipfile.ZipFile(D/'data.zip') as z:rows=list(csv.DictReader(io.TextIOWrapper(z.open('google_review_ratings.csv'),encoding='utf-8-sig')))
data={}
for r in rows:
 try:a=np.array([float(r[f'Category {j}']) for j in [3,4,6,23,24]])
 except (ValueError,TypeError):continue
 if not np.isfinite(a).all() or not ((a>=1)&(a<=5)).all():continue
 req(r['User'] not in data,'duplicate');data[r['User']]=a
u=sorted(data,key=lambda x:digest('travel-v1:'+x));n=len(u);tr=u[:int(.6*n)];va=u[int(.6*n):int(.8*n)];te=u[int(.8*n):]
req(not(set(tr)&set(va) or set(tr)&set(te) or set(va)&set(te)),'split')
y=lambda us:np.array([int(data[x][-1]>=4) for x in us])
sig=lambda z:1/(1+np.exp(-np.clip(z,-35,35)))
logit=lambda p:np.log(np.clip(p,1e-8,1-1e-8)/np.clip(1-p,1e-8,1))
def loss(y,p):
 p=np.clip(p,1e-8,1-1e-8);return -y*np.log(p)-(1-y)*np.log1p(-p)
def metric(y,p):
 p=np.array(p);a=(p>=.5)==y;c=np.maximum(p,1-p);bins=np.minimum((10*c).astype(int),9);ece=sum((bins==b).mean()*abs(c[bins==b].mean()-a[bins==b].mean()) for b in range(10) if (bins==b).any())
 return dict(nll=float(loss(y,p).mean()),brier=float(((p-y)**2).mean()),accuracy=float(a.mean()),ece=float(ece))
p0=(y(tr).sum()+.5)/(len(tr)+1)
def feats(h,quad):
 x=(np.array(h)-3)/2
 return np.array([1,*x,*([x[i]*x[j] for i in range(4) for j in range(i,4)] if quad else [])])
def fit(quad):
 X=np.stack([feats(data[x][:4],quad) for x in tr]);w=np.zeros(X.shape[1]);reg=np.array([0]+[.02]*(len(w)-1))
 for _ in range(600):w-=.2*(X.T@(sig(X@w)-y(tr))/len(tr)+reg*w)
 return w
w1,w2=fit(False),fit(True)
def stat(us):
 a=np.stack([data[x][:4] for x in us]);return dict(uniform=np.full(len(us),.5),population=np.full(len(us),p0),support_prior=((a>=4).sum(1)+2*p0)/6,linear=sig(np.stack([feats(h,False) for h in a])@w1),quadratic=sig(np.stack([feats(h,True) for h in a])@w2))
def score(us,p):return {k:metric(y(us),v) for k,v in p.items()}
vs,ts=stat(va),stat(te);vm=score(va,vs);chosen=min(vm,key=lambda k:vm[k]['nll'])
print('CPU',len(rows),n,[len(tr),len(va),len(te)],chosen,json.dumps(score(te,ts)),flush=True)
nt=tr[:20]+va[:12]+te[:32];a,b=20,32
root=pathlib.Path.home()/'halo-training';adapter=root/'adapters/gemma2-2b-manager-sft-v2';ash=sha(adapter/'adapters.safetensors')
req(ash=='034bda67be209435b40d9b96b417dfd5bbd492b968352db5336c02822d123ba5','adapter')
base=root/'hf-clean/hub/models--mlx-community--gemma-2-2b-it/snapshots/dc6514a8ea1e44d4d0add8090093b5e8857ea435'
names=['beaches','parks','museums','viewpoints']
def donor(x):return data[min(tr,key=lambda t:digest('travel-donor:'+x+':'+t)) if x not in tr else min((t for t in tr if t!=x),key=lambda t:digest('travel-donor:'+x+':'+t))][:4]
def native(ap,modes):
 m,t=load(str(base),**({'adapter_path':str(ap)} if ap else {}))
 aa,bb=[t.encode(q,add_special_tokens=False) for q in ('A','B')];req(len(aa)==len(bb)==1 and aa!=bb,'tokens')
 ix=mx.array([aa[0],bb[0]]);out={k:[] for k in modes}
 for i,x in enumerate(nt):
  for k in modes:
   h=data[x][:4] if k=='own' else donor(x) if k=='donor' else None
   s='No other ratings provided.' if h is None else 'Other category mean ratings on 1 to 5 scale: '+', '.join(f'{j}: {v:.3g}' for j,v in zip(names,h))+'.'
   ps=[]
   for flip in (False,True):
    for rev in (False,True):
     labels=['below 4','at least 4'] if flip else ['at least 4','below 4'];opt=['A: '+labels[0],'B: '+labels[1]]
     if rev:opt=opt[::-1]
     msg='Predict a traveler’s mean rating for gardens on a 1 to 5 scale. '+s+' Choose one response. '+' '.join(opt)+'. Reply only A or B.'
     prompt=t.apply_chat_template([{'role':'user','content':msg}],tokenize=False,add_generation_prompt=True)
     z=m(mx.array([t.encode(prompt,add_special_tokens=False)]))[0,-1,:].astype(mx.float32);p=mx.softmax(z[ix]);mx.eval(p);ps.append(float(p[int(flip)].item()))
   out[k].append(ps)
  if (i+1)%8==0:print('native',bool(ap),i+1,len(nt),flush=True)
 del m,t;gc.collect();mx.clear_cache()
 return {k:np.array(v) for k,v in out.items()}
start=time.perf_counter();basep=native(None,['own']);mp=native(adapter,['own','none','donor'])
pred=stat(nt);pred.update(base=basep['own'].mean(1),**{'manager_'+k:v.mean(1) for k,v in mp.items()})
prior=pred[chosen];r=logit(mp['own'])-logit(mp['none'].mean(1))[:,None];X=np.stack([np.ones_like(r),r],axis=-1);offset=logit(prior)[:,None]
def head(lam):
 w=np.zeros(2);xx=X[:a];yy=y(nt[:a])[:,None];oo=offset[:a]
 for _ in range(600):
  p=sig(oo+xx@w);grad=np.mean((p-yy)[...,None]*xx,axis=(0,1))+.02*w
  grad+=2*lam*np.mean(((p-p.mean(1,keepdims=True))*p*(1-p))[...,None]*xx,axis=(0,1));w-=.2*grad
 return w
h0,h1=head(0),head(1)
for k,w in [('residual',h0),('invariant',h1)]:pred[k]=sig(offset+X@w).mean(1)
grid=np.linspace(0,1,11);alpha=min(grid,key=lambda x:loss(y(nt[a:b]),((1-x)*prior+x*pred['invariant'])[a:b]).mean());pred['gate']=(1-alpha)*prior+alpha*pred['invariant']
rob={}
for k,q in [('base',basep['own']),*[(f'manager_{k}',v) for k,v in mp.items()],('residual',sig(offset+X@h0)),('invariant',sig(offset+X@h1))]:
 q=q[b:];rob[k]=dict(label_gap_fixed_position=float(np.abs(q[:,:2]-q[:,[3,2]]).mean()),display_gap_fixed_label=float(np.abs(q[:,::2]-q[:,1::2]).mean()),variant_sd=float(q.std(1).mean()))
test={k:v[b:] for k,v in pred.items()};val={k:v[a:b] for k,v in pred.items()};ym=y(nt[b:]);met=score(nt[b:],test)
rng=np.random.default_rng(20261214);boot=rng.integers(0,len(ym),(4000,len(ym)))
def contrast(k,l):
 d=loss(ym,test[k])-loss(ym,test[l]);return dict(delta=float(d.mean()),ci95=np.quantile(d[boot].mean(1),[.025,.975]).tolist())
err=max(abs(met[k]['nll']-sum(-math.log(max(1e-8,min(1-1e-8,float(p if yy else 1-p)))) for yy,p in zip(ym,v))/len(ym)) for k,v in test.items());req(err<1e-12,'arithmetic')
weights=dict(linear=w1.tolist(),quadratic=w2.tolist(),head0=h0.tolist(),head1=h1.tolist(),alpha=float(alpha),prior=chosen,population=float(p0));(D/'weights.json').write_text(json.dumps(weights,sort_keys=True,indent=2)+'\n');req(json.loads((D/'weights.json').read_text())==weights,'reload')
receipt=dict(source='UCI 485 CC BY 4.0',archive_sha256=sha(D/'data.zip'),protocol_sha256=sha(D/'protocol.md'),code_sha256=sha(D/'travel_invariant.py'),weights_sha256=sha(D/'weights.json'),raw=len(rows),eligible=n,split=[len(tr),len(va),len(te)],native_split=[a,b-a,len(nt)-b],stat_validation=vm,stat_test=score(te,ts),native_validation=score(nt[a:b],val),native_test=met,chosen_prior=chosen,alpha=float(alpha),robustness=rob,contrasts={k+'-minus-'+l:contrast(k,l) for k,l in [('manager_own','base'),('manager_own','manager_donor'),('manager_own','manager_none'),('manager_own',chosen),('invariant',chosen),('invariant','residual'),('gate',chosen)]},forwards=len(nt)*16,seconds=time.perf_counter()-start,adapter_sha256=ash,base_snapshot=base.name,device=str(mx.default_device()),numpy=np.__version__,independent_error=err,weights=weights)
(D/'receipt.json').write_text(json.dumps(receipt,sort_keys=True,indent=2)+'\n');print(json.dumps(receipt),flush=True)
