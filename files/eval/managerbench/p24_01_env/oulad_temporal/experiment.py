import csv, hashlib, json, pathlib, collections, math, time, sys, gc, importlib.metadata as md
import numpy as np
import mlx.core as mx
import mlx.nn as nn
import mlx.optimizers as opt
from mlx.utils import tree_flatten
from mlx_lm import load
from mlx_lm.tuner.utils import linear_to_lora_layers
D=pathlib.Path(__file__).resolve().parent
B=pathlib.Path.home()/"halo-training/hf-clean/hub/models--mlx-community--gemma-2-2b-it/snapshots/dc6514a8ea1e44d4d0add8090093b5e8857ea435"
OLD=pathlib.Path.home()/"halo-training/adapters/gemma2-2b-manager-sft-v2"
def req(x,m):
 if not x: raise ValueError(m)
def sha(b): return hashlib.sha256(b).hexdigest()
def hf(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(4*1024*1024),b''): h.update(b)
 return h.hexdigest()
def save(n,x): (D/n).write_text(json.dumps(x,sort_keys=True,indent=2,allow_nan=False)+'\n')
def hkey(p): return sha(('oulad-v1:'+p).encode())
def split(p):
 i=int(hkey(p),16)%10
 return 'train' if i<6 else 'val' if i<8 else 'test'
sources={'assessments.csv':'9ce92381e4a0ac457f8e251b2eb2c179ed51e023ab30d1d671a0268bd62316ba','studentAssessment.csv':'b1839e17618a5de36b6d189a242d3123f7939a56c8c9ccef0c17b9199c614a6b'}
req(all(hf(D/k)==v for k,v in sources.items()),'source')
groups=collections.defaultdict(list)
for r in csv.DictReader(open(D/'assessments.csv')):
 if r['assessment_type']=='TMA' and r['date'].isdigit():
  groups[(r['code_module'],r['code_presentation'])].append((int(r['date']),r['id_assessment'],float(r['weight'])))
plan={'train':[('BBB','2013B'),('DDD','2013B'),('FFF','2013B')],'val':[('EEE','2014B')],'test':[('AAA','2014J'),('CCC','2014J')]}
schedule={k:sorted(groups[k])[:3] for ks in plan.values() for k in ks}
req(all(len(a)==3 and a[0][0]<a[1][0]<a[2][0] for a in schedule.values()),'schedule')
def dataset(part):
 ids={a[1] for g in plan[part] for a in schedule[g]}
 rows=collections.defaultdict(dict); raw=0
 for r in csv.DictReader(open(D/'studentAssessment.csv')):
  p=r['id_student']; a=r['id_assessment']
  if split(p)!=part or a not in ids: continue
  raw+=1
  if r['is_banked']!='0' or not r['date_submitted'].lstrip('-').isdigit(): continue
  day=int(r['date_submitted'])
  rows[p][a]=min(rows[p].get(a,day),day)
 out=[]
 for p in sorted(rows,key=hkey):
  hist=rows[p]
  for g in plan[part]:
   a,b,c=schedule[g]; cutoff=b[0]
   days=[hist.get(a[1]),hist.get(b[1])]
   days=[v if v is not None and v<=cutoff else None for v in days]
   if all(v is None for v in days): continue
   target=hist.get(c[1])
   if target is not None and target<=cutoff: continue
   states=[0 if v is None else 1 if v<=j[0] else 2 for v,j in zip(days,[a,b])]
   lead=[0 if v is None else float(np.clip((j[0]-v)/30,-2,2)) for v,j in zip(days,[a,b])]
   out.append(dict(pid=p,module=g[0],term=g[1],gap=c[0]-cutoff,weight=c[2],states=states,lead=lead,y=int(target is not None and cutoff<target<=c[0])))
   break
 return out,raw
def x(r,history=True):
 a=[1,(r['gap']-45)/30,(r['weight']-15)/20]
 if history: a += [int(s==1) for s in r['states']]+[int(s==2) for s in r['states']]+r['lead']
 return a
def sigmoid(z): return 1/(1+np.exp(-np.clip(z,-40,40)))
def fit(rows,history):
 X=np.array([x(r,history) for r in rows]);y=np.array([r['y'] for r in rows]);w=np.zeros(X.shape[1]); reg=np.ones(len(w))*.02;reg[0]=0
 for _ in range(300): w-=.15*(X.T@(sigmoid(X@w)-y)/len(y)+reg*w)
 return w
def donor(rows):
 pools=collections.defaultdict(list)
 for r in rows:pools[r['module']].append(r)
 out={}
 for k,rs in pools.items():
  req(len(rs)>1,'donor pool')
  for r,s in zip(rs,rs[1:]+rs[:1]):
   req(r['pid']!=s['pid'],'donor')
   out[r['pid']]={**r,'states':s['states'],'lead':s['lead']}
 return [out[r['pid']] for r in rows]
def losses(y,p):
 p=np.clip(p,1e-7,1-1e-7);return -y*np.log(p)-(1-y)*np.log1p(-p)
def metrics(y,p):
 p=np.array(p,dtype=float); y=np.array(y)
 return dict(nll=float(losses(y,p).mean()),brier=float(np.mean((p-y)**2)),accuracy=float(np.mean((p>=.5)==y)),ece=float(sum(np.mean((p>=i/10)&(p<(i+1)/10 if i<9 else p<=1))*abs(p[(p>=i/10)&(p<(i+1)/10 if i<9 else p<=1)].mean()-y[(p>=i/10)&(p<(i+1)/10 if i<9 else p<=1)].mean()) for i in range(10) if np.any((p>=i/10)&(p<(i+1)/10 if i<9 else p<=1)))))
start=time.monotonic()
tr,ntr=dataset('train');va,nva=dataset('val');req(len(tr)>24 and len(va)>20,'development size')
pop=(sum(r['y'] for r in tr)+1)/(len(tr)+2)
table=collections.defaultdict(lambda:[0,0])
for r in tr: k=tuple(r['states']);table[k][0]+=r['y'];table[k][1]+=1
w0=fit(tr,False);w1=fit(tr,True)
def stat(rows):
 return {'uniform':np.full(len(rows),.5),'population':np.full(len(rows),pop),'personal':np.array([(sum(s==1 for s in r['states'])+4*pop)/6 for r in rows]),'stratified':np.array([(table[tuple(r['states'])][0]+20*pop)/(table[tuple(r['states'])][1]+20) for r in rows]),'logistic_none':sigmoid(np.array([x(r,False) for r in rows])@w0),'logistic_own':sigmoid(np.array([x(r) for r in rows])@w1)}
v=stat(va); vy=np.array([r['y'] for r in va]);vs={k:metrics(vy,p) for k,p in v.items()};selected=min(vs,key=lambda k:vs[k]['nll'])
save('stat_weights.json',{'w0':w0.tolist(),'w1':w1.tolist(),'population':pop,'stratified':{','.join(map(str,k)):z for k,z in table.items()},'selected':selected})
rw=json.loads((D/'stat_weights.json').read_text());req(np.array_equal(w0,rw['w0']) and np.array_equal(w1,rw['w1']),'stat reload')
print('DEV',len(tr),len(va),selected,vs,flush=True)
req(hf(B/'model.safetensors')=='a2692112b3ca3521ecc90ceb97af325f78ac69a77c3fbc0f77260cbae8928c36','base')
req(mx.default_device()==mx.gpu and mx.metal.is_available(),'gpu')
mx.random.seed(20261214)
m,t=load(str(B));m.freeze()
cfg={'num_layers':1,'fine_tune_type':'lora','lora_parameters':{'rank':2,'scale':4.,'dropout':0.,'keys':['self_attn.q_proj','self_attn.v_proj']}}
linear_to_lora_layers(m,1,cfg['lora_parameters']);params=sum(v.size for k,v in tree_flatten(m.trainable_parameters()))
a=t.encode('A',add_special_tokens=False);b=t.encode('B',add_special_tokens=False)
req(len(a)==len(b)==1 and a!=b,'tokens');ix=mx.array([a[0],b[0]])
def prompt(r,flip,history=True):
 msg=f"A distance-learning student has a third tutor-marked assignment due in {r['gap']} days, worth {r['weight']:g}% of the course grade. At this point they have not yet submitted it."
 if history:
  for j,s in enumerate(r['states']):
   desc=['not submitted as of now','submitted on or before its deadline','submitted after its deadline'][s]
   msg+=f" Assignment {j+1}: {desc}."
 msg+=" Predict whether they will submit the third assignment by its deadline. A: "+('No' if flip else 'Yes')+". B: "+('Yes' if flip else 'No')+". Reply only A or B."
 return msg
def tokens(r,flip,history=True): return t.apply_chat_template([{'role':'user','content':prompt(r,flip,history)}],add_generation_prompt=True,return_dict=False)
def pair(r):
 out=[tokens(r,f) for f in (False,True)]
 L=max(map(len,out)); arr=mx.array([v+[0]*(L-len(v)) for v in out]); pos=mx.array([len(v)-1 for v in out]); y=mx.array([1-r['y'],r['y']])
 return arr,pos,y,sha(json.dumps(out,separators=(',',':')).encode())
def loss(model,arr,pos,y):
 logits=model(arr)[mx.arange(2),pos,:].astype(mx.float32)[:,ix]
 return nn.losses.cross_entropy(logits,y).mean()
o=opt.Adam(learning_rate=1e-4);o.init(m.trainable_parameters());f=nn.value_and_grad(m,loss)
from mlx.utils import tree_unflatten
events=[];reports=[];chain='0'*64
initial={k:mx.array(v) for k,v in tree_flatten(m.trainable_parameters())};mx.eval(initial)
for step in range(12):
 acc=None;ll=0.
 for r in tr[2*step:2*step+2]:
  req(split(r['pid'])=='train' and (r['module'],r['term']) in plan['train'],'train row')
  arr,pos,y,ts=pair(r);v,g=f(m,arr,pos,y)
  g={k:v.astype(mx.float32) for k,v in tree_flatten(g)};mx.eval(g,v);ll+=float(v.item())
  acc=g if acc is None else {k:acc[k]+g[k] for k in g};mx.eval(acc)
  e={'pid':r['pid'],'module':r['module'],'term':r['term'],'step':step+1,'token_hash':ts,'semantic_target':r['y']};chain=sha(json.dumps([chain,e],sort_keys=True).encode());events.append({**e,'chain':chain})
 grads={k:(acc[k]/2).astype(v.dtype) for k,v in tree_flatten(m.trainable_parameters())}
 o.update(m,tree_unflatten(list(grads.items())));mx.eval(m.parameters(),o.state);reports.append(ll/2);print('STEP',step+1,ll/2,flush=True)
weights=dict(tree_flatten(m.trainable_parameters()));mx.save_safetensors(str(D/'new.safetensors'),weights)
newhash=hf(D/'new.safetensors');re=mx.load(str(D/'new.safetensors'))
delta=max(float(mx.max(mx.abs(v.astype(mx.float32)-initial[k].astype(mx.float32))).item()) for k,v in weights.items())
req(delta>0 and all(np.array_equal(np.array(v),np.array(re[k])) for k,v in weights.items()),'weights')
save('private_training.json',events);save('training.json',{'updates':12,'participants':24,'paired_prompts':48,'params':params,'losses':reports,'weights_sha':newhash,'max_delta':delta,'chain':chain})
del m,f,o,weights,re,initial,acc,grads;gc.collect();mx.clear_cache()
# All candidate weights frozen before test label extraction.
te,nte=dataset('test');req(len(te)>=32 and not(set(r['pid'] for r in tr)&set(r['pid'] for r in te)) and not(set(r['pid'] for r in va)&set(r['pid'] for r in te)),'test separation')
ty=np.array([r['y'] for r in te]);sp=stat(te);ds=stat(donor(te))
sp['stratified_donor']=ds['stratified'];sp['logistic_donor']=ds['logistic_own']
full={k:metrics(ty,p) for k,p in sp.items()}
ev=te[:32];ey=ty[:32];ed=donor(te)[:32];pred={k:p[:32].tolist() for k,p in sp.items()}
def forward(model,r,flip,history):
 z=model(mx.array([tokens(r,flip,history)]))[0,-1,:].astype(mx.float32)
 p=float(mx.softmax(z[ix])[0].item());return 1-p if flip else p
gaps={};raw={}
for name in ['base','old_manager','new']:
 if name=='old_manager': m,t=load(str(B),adapter_path=str(OLD))
 else:
  m,t=load(str(B))
  if name=='new':
   m.freeze();linear_to_lora_layers(m,1,cfg['lora_parameters']);m.load_weights(list(mx.load(str(D/'new.safetensors')).items()),strict=False)
 m.eval()
 for cond,rs,history in [('own',ev,True),('donor',ed,True),('none',ev,False)]:
  key=name+'_'+cond
  pairs=[[forward(m,r,flip,history) for flip in (False,True)] for r in rs]
  pa=np.array(pairs);pred[key]=pa.mean(1).tolist();gaps[key]=float(np.abs(pa[:,0]-pa[:,1]).mean());raw[key]=pairs
 print('NATIVE',name,{k:metrics(ey,p) for k,p in pred.items() if k.startswith(name+'_')},flush=True)
 del m;gc.collect();mx.clear_cache()
native={k:metrics(ey,p) for k,p in pred.items()}
rng=np.random.default_rng(42);contrast={}
def ci(y,p,q):
 d=losses(y,np.array(p))-losses(y,np.array(q));ix=rng.integers(0,len(d),(2000,len(d)));return {'delta':float(d.mean()),'ci':np.quantile(d[ix].mean(1),[.025,.975]).tolist()}
for k,j in [('new_own','base_own'),('new_own','old_manager_own'),('new_own','new_donor'),('new_own','new_none'),('new_own',selected),('old_manager_own','old_manager_donor')]: contrast[k+'-'+j]=ci(ey,pred[k],pred[j])
contrast['logistic_own-logistic_donor_full']=ci(ty,sp['logistic_own'],sp['logistic_donor'])
save('private_eval.json',{'full_y':ty.tolist(),'full_pred':{k:p.tolist() for k,p in sp.items()},'native_y':ey.tolist(),'native_pred':pred,'raw':raw})
receipt={'status':'PARTIAL_EXTERNAL_SOURCE_NO_PROMOTION','source_hashes':sources,'source_zip_sha':hf(D/'source.zip'),'protocol_sha':hf(D/'protocol.md'),'script_sha':hf(D/'experiment.py'),'base_sha':hf(B/'model.safetensors'),'old_adapter_sha':hf(OLD/'adapters.safetensors'),'stat_weights_sha':hf(D/'stat_weights.json'),'new_adapter_sha':newhash,'splits':{k:{'n':len(rs),'positives':sum(r['y'] for r in rs),'modules':dict(collections.Counter(r['module'] for r in rs)),'source_rows':n} for k,rs,n in [('train',tr,ntr),('val',va,nva),('test',te,nte)]},'native_test_n':len(ev),'native_positives':int(ey.sum()),'native_forwards':len(ev)*3*3*2,'train_updates':12,'train_participants':24,'train_prompts':48,'trainable_params':params,'train_max_delta':delta,'val':vs,'selected':selected,'full_test':full,'native':native,'gaps':gaps,'contrasts':contrast,'device':str(mx.default_device()),'numpy':np.__version__,'mlx':md.version('mlx'),'mlx_lm':md.version('mlx-lm'),'seconds':time.monotonic()-start,'peak_gb':mx.get_peak_memory()/1e9,'limitations':'New source relative to recent experiments, indexed history incomplete; one study, not true cross-study training transfer because local adapter fit on OULAD train; two test modules; historical/base contamination unknown; outcome is observed submission not intent, grade or wellbeing; missing/banked negative; no causal or deployment claims.'}
save('receipt.json',receipt);print('FINAL',json.dumps(receipt),flush=True)
