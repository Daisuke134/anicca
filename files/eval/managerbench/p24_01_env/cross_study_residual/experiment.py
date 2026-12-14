import csv,hashlib,json,math,pathlib,zipfile,io,collections,gc,time,types
import numpy as np
import mlx.core as mx
from mlx_lm import load
from mlx_lm.tuner.utils import linear_to_lora_layers
D=pathlib.Path(__file__).resolve().parent
S=D.parent/'oulad-temporal-20261214'
B=pathlib.Path.home()/'halo-training/hf-clean/hub/models--mlx-community--gemma-2-2b-it/snapshots/dc6514a8ea1e44d4d0add8090093b5e8857ea435'
OLD=pathlib.Path.home()/'halo-training/adapters/gemma2-2b-manager-sft-v2'
def req(x,m):
 if not x: raise ValueError(m)
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1048576),b''): h.update(b)
 return h.hexdigest()
def save(name,obj): (D/name).write_text(json.dumps(obj,sort_keys=True,indent=2,allow_nan=False)+'\n')
def sig(z): return 1/(1+np.exp(-np.clip(z,-40,40)))
def logit(p):
 p=np.clip(p,1e-6,1-1e-6);return np.log(p)-np.log1p(-p)
def loss(y,p):
 p=np.clip(p,1e-7,1-1e-7);return -y*np.log(p)-(1-y)*np.log1p(-p)
def metrics(y,p):
 y=np.asarray(y);p=np.asarray(p);return {'nll':float(loss(y,p).mean()),'brier':float(np.mean((p-y)**2)),'accuracy':float(np.mean((p>=.5)==y)),'ece':float(sum(np.mean(mask)*abs(p[mask].mean()-y[mask].mean()) for i in range(10) if np.any(mask:=(p>=i/10)&(p< (i+1)/10 if i<9 else p<=1))))}
start=time.monotonic()
rec=json.loads((S/'receipt.json').read_text())
req(sha(S/'experiment.py')==rec['script_sha'],'source script');req(sha(S/'new.safetensors')==rec['new_adapter_sha'],'direct adapter')
req(sha(B/'model.safetensors')==rec['base_sha'],'base');req(sha(OLD/'adapters.safetensors')==rec['old_adapter_sha'],'old')
req(sha(D/'source.zip')=='82ae9d66437b9808df42e8c89d2bb179c46e9cfbcf06f38abc1d20b3b747e177','target archive')
req(mx.default_device()==mx.gpu and mx.metal.is_available(),'gpu')
src=types.ModuleType('source');src.__file__=str(S/'experiment.py')
exec(compile((S/'experiment.py').read_text().split('start=time.monotonic()')[0],src.__file__,'exec'),src.__dict__)
tr,_=src.dataset('train');va,_=src.dataset('val')
# Source training only: disjoint prior fit and residual calibration. No source Test extraction.
a=[r for r in tr if int(src.hkey(r['pid']),16)%5!=0]
b=[r for r in tr if int(src.hkey(r['pid']),16)%5==0]
req(not(set(r['pid'] for r in a)&set(r['pid'] for r in b)),'inner separation')
patterns=[(0,0),(0,1),(1,0),(1,1)]
def pat(r): return tuple(int(s==1) for s in r['states'])
pop=(sum(r['y'] for r in a)+1)/(len(a)+2)
counts={h:[sum(r['y'] for r in a if pat(r)==h),sum(pat(r)==h for r in a)] for h in patterns}
pri={h:(s+20*pop)/(n+20) for h,(s,n) in counts.items()}
def prompt(domain,h,flip,condition):
 if domain=='source':
  msg='A distance-learning student has not yet submitted their third tutor-marked assignment. Predict whether they will submit it by its deadline.'
  phrase='submitted on time'
 else:
  msg='A secondary-school mathematics student has completed the first two grading periods. Predict whether their final grade will be at least 10 out of 20.'
  phrase='grade at least 10 out of 20'
 if h is not None:
  msg+=' Earlier observed outcomes: first '+phrase+' '+str(bool(h[0]))+'; second '+phrase+' '+str(bool(h[1]))+'.'
 if condition: msg+=f' A reference-class statistical forecast (from a different educational sample if applicable) is {pri[h] if h is not None else pop:.6f}. Use it as a prior, not a known outcome.'
 msg+=' A: '+('No' if flip else 'Yes')+'. B: '+('Yes' if flip else 'No')+'. Reply only A or B.'
 return msg
cfg={'rank':2,'scale':4.,'dropout':0.,'keys':['self_attn.q_proj','self_attn.v_proj']}
# Native forward cache by unique exact prompts, not individual inference count.
def predict(domain,models):
 results={}
 for name in models:
  if name=='old': m,t=load(str(B),adapter_path=str(OLD))
  else:
   m,t=load(str(B))
   if name=='direct':
    m.freeze();linear_to_lora_layers(m,1,cfg);m.load_weights(list(mx.load(str(S/'new.safetensors')).items()),strict=False)
  m.eval();aa=t.encode('A',add_special_tokens=False);bb=t.encode('B',add_special_tokens=False);req(len(aa)==len(bb)==1 and aa!=bb,'labels');ix=mx.array([aa[0],bb[0]])
  for cond in (False,True):
   if cond and name!='old':continue
   for h in patterns+[None]:
    p=[]
    for flip in (False,True):
     ids=t.apply_chat_template([{'role':'user','content':prompt(domain,h,flip,cond)}],add_generation_prompt=True,return_dict=False)
     z=m(mx.array([ids]))[0,-1,:].astype(mx.float32)
     q=float(mx.softmax(z[ix])[0].item());p.append(1-q if flip else q)
    results[(name,cond,h)]=p
  del m;gc.collect();mx.clear_cache()
 return results
def mean(raw,name,cond,h):return float(np.mean(raw[(name,cond,h)]))
source=predict('source',['base','old','direct'])
# Frozen source prior offset model. Fit source calibration only, no target examples.
def design(h,raw):
 p=pri[h] if h is not None else pop
 z=logit(mean(raw,'old',True,h))-logit(p)
 return float(logit(p)),float(z)
X=np.array([design(pat(r),source) for r in b]); y=np.array([r['y'] for r in b]);weights={}
for name in ('intercept','residual'):
 A=np.ones((len(b),1)) if name=='intercept' else np.column_stack([np.ones(len(b)),X[:,1]])
 w=np.zeros(A.shape[1])
 for _ in range(300): w-=.1*(A.T@(sig(X[:,0]+A@w)-y)/len(y)+.02*w)
 weights[name]=w.tolist()
def forecasts(h,raw):
 p=pri[h] if h is not None else pop
 o,z=design(h,raw)
 return {'uniform':.5,'population':pop,'prior':p,'last_outcome':(.9 if h[1] else .1) if h is not None else pop,
 'base':mean(raw,'base',False,h),'old_manager':mean(raw,'old',False,h),'direct_lora':mean(raw,'direct',False,h),
 'prior_prompt_old':mean(raw,'old',True,h),'intercept':float(sig(o+weights['intercept'][0])),
 'residual':float(sig(o+weights['residual'][0]+weights['residual'][1]*z))}
def matrix(hs,raw):return {k:np.array([forecasts(h,raw)[k] for h in hs]) for k in forecasts(patterns[0],raw)}
v=matrix([pat(r) for r in va],source);vy=np.array([r['y'] for r in va]);vs={k:metrics(vy,p) for k,p in v.items()}
selected=min(vs,key=lambda k:vs[k]['nll'])
save('weights.json',{'population':pop,'counts':{str(h):v for h,v in counts.items()},'prior':{str(h):p for h,p in pri.items()},'weights':weights,'selected':selected})
frozen=sha(D/'weights.json'); req(json.loads((D/'weights.json').read_text())['weights']==weights,'reload')
print('SOURCE_FROZEN',len(a),len(b),len(va),selected,weights,vs,flush=True)
# Only now compute target domain forecasts (fixed semantic patterns) and open target labels.
target=predict('target',['base','old','direct'])
with zipfile.ZipFile(D/'source.zip') as outer:
 with zipfile.ZipFile(io.BytesIO(outer.read('student.zip'))) as inner:
  raw=inner.read('student-mat.csv')
matsha=hashlib.sha256(raw).hexdigest()
rows=list(csv.DictReader(io.StringIO(raw.decode()),delimiter=';'))
req(len(rows)==395,'math count')
req(all(0<=int(r[k])<=20 for r in rows for k in ('G1','G2','G3')),'grades')
hs=[(int(int(r['G1'])>=10),int(int(r['G2'])>=10)) for r in rows]; yy=np.array([int(int(r['G3'])>=10) for r in rows])
pred=matrix(hs,target)
rng=np.random.default_rng(20261214);order=rng.permutation(len(rows));donor=np.empty(len(rows),dtype=int);donor[order]=np.roll(order,1);req(np.all(donor!=np.arange(len(rows))),'derangement')
dp=matrix([hs[j] for j in donor],target);npred=matrix([None]*len(rows),target)
for k in ['prior','old_manager','direct_lora','residual','prior_prompt_old']:
 pred[k+'_donor']=dp[k];pred[k+'_none']=npred[k]
scores={k:metrics(yy,p) for k,p in pred.items()}
contrasts={}
for k,j in [('residual','prior'),('residual','intercept'),('residual','residual_donor'),('residual','residual_none'),('old_manager','base'),('direct_lora','old_manager'),(selected,'prior')]:
 diff=loss(yy,pred[k])-loss(yy,pred[j]);ii=rng.integers(0,len(yy),(4000,len(yy)));contrasts[k+'-'+j]={'delta':float(diff.mean()),'ci':np.quantile(diff[ii].mean(1),[.025,.975]).tolist()}
# Aggregate counts and per-pattern predictions only; donor/none scores independent scalar check in separate process.
private={'labels':yy.tolist(),'predictions':{k:p.tolist() for k,p in pred.items()}}
save('private_eval.json',private)
gaps={domain:{name:float(np.mean([abs(raw[(name,cond,h)][0]-raw[(name,cond,h)][1]) for h in patterns])) for name,cond in [('base',False),('old',False),('direct',False)]} for domain,raw in [('source',source),('target',target)]}
req(sha(D/'weights.json')==frozen,'frozen weights')
receipt={'status':'PARTIAL_CROSS_STUDY_NO_PROMOTION','source_train_prior_n':len(a),'source_train_residual_n':len(b),'source_val_n':len(va),'target_n':len(rows),'target_positive':int(yy.sum()),'source_train_prior_counts':{str(h):v for h,v in counts.items()},'val':vs,'selected':selected,'target':scores,'contrasts':contrasts,'gaps':gaps,'weights_sha':frozen,'source_receipt_sha':sha(S/'receipt.json'),'source_code_sha':sha(S/'experiment.py'),'target_zip_sha':sha(D/'source.zip'),'math_sha':matsha,'script_sha':sha(D/'experiment.py'),'protocol_sha':sha(D/'protocol.md'),'base_sha':rec['base_sha'],'old_adapter_sha':rec['old_adapter_sha'],'direct_adapter_sha':rec['new_adapter_sha'],'native_forwards':len(source)*2+len(target)*2,'updates':600,'seconds':time.monotonic()-start,'peak_gb':mx.get_peak_memory()/1e9,'limitations':'Source binary on-time submission and target grade pass are different constructs; transfer diagnostic only, no action or wellbeing inference; anonymous target row identities not verified; source and target datasets historically public, pretraining and old adapter lineage unknown; target known to researchers, no target labels used in fit or selection this run. No target-local calibration or new LoRA training. 4 unique history patterns; row bootstrap assumes independent rows, two schools and no participant ID. No production or model promotion.'}
save('receipt.json',receipt);print('FINAL',json.dumps(receipt),flush=True)

