import pathlib,sys,csv,json,hashlib,time,math,gc
import numpy as np
import mlx.core as mx, mlx.nn as nn, mlx.optimizers as opt
from mlx.utils import tree_flatten,tree_unflatten
from mlx_lm import load
from mlx_lm.tuner.utils import linear_to_lora_layers
D=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'igt-reward-ablation-20261214'))
import ablation as A
R=A.R
H=pathlib.Path.home()/'halo-training'
B=H/'hf-clean/hub/models--mlx-community--gemma-2-2b-it/snapshots/dc6514a8ea1e44d4d0add8090093b5e8857ea435'
OLD=H/'adapters/gemma2-2b-manager-sft-v2'
W=D.parent/'igt-reward-ablation-20261214'/'weights.json'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def req(b,msg):
 if not b:raise ValueError(msg)
def save(name,obj):R.save(D/name,obj)
req(sha(W)=='09789ff8cd785aeb207edbb934eeebd2d98e85de36b68f2a983f08612f298a5d','prior hash')
w=json.loads(W.read_text())
req(w['selected']=='reward_linear','prior selection')
basehash=sha(B/'model.safetensors')
req(basehash=='a2692112b3ca3521ecc90ceb97af325f78ac69a77c3fbc0f77260cbae8928c36','base')
oldhash=sha(OLD/'adapters.safetensors')
req(mx.default_device()==mx.gpu,'GPU')
start=time.monotonic();fwd=0
cfg={'rank':2,'scale':4.,'dropout':0.,'keys':['self_attn.q_proj','self_attn.v_proj']}
def add(m):
 m.freeze();linear_to_lora_layers(m,1,cfg)
def flat(m):return dict(tree_flatten(m.trainable_parameters()))
def diff(a,b):return max(float(mx.max(mx.abs(a[k].astype(mx.float32)-b[k].astype(mx.float32))).item()) for k in a)
def order_ids(n,tag,k):return sorted(range(n),key=lambda i:hashlib.sha256(f'{tag}:{i}'.encode()).hexdigest())[:k]
def prompt(t,y,r,p,shift):
 order=[(j+shift)%4 for j in range(4)]
 text='A participant repeatedly chooses one of four options. Predict their next choice using their previous actions and observed outcomes. Last 20 choices: '+','.join(str(int(x)+1) for x in y[-20:])+'. Observed outcomes in the same order: '+','.join(f'{x:.2f}' for x in r[-20:])+'. Counts over all past choices: '+','.join(str(int(x)) for x in np.bincount(y,minlength=4))+'. A statistical prior gives probabilities for options 1,2,3,4: '+','.join(f'{x:.5f}' for x in p)+'. Reply only with '+', '.join(f'{a} for option {j+1}' for a,j in zip('ABCD',order))+'.'
 ids=t.apply_chat_template([{'role':'user','content':text}],add_generation_prompt=True,return_dict=False)
 return list(map(int,ids)),order
def ix_for(t):
 z=[t.encode(a,add_special_tokens=False) for a in 'ABCD'];req(all(len(a)==1 for a in z) and len({a[0] for a in z})==4,'labels')
 return mx.array([a[0] for a in z])
def pack(t,y,r,p,i,shift):
 ids,order=prompt(t,y[i,:50],r[i,:50],p[i],shift)
 return mx.array([ids]),mx.array(np.log(p[i,order]),dtype=mx.float32),int(order.index(int(y[i,50]))),order,ids
def loss(m,x,lp,target,ix):
 z=m(x)[0,-1,:].astype(mx.float32)[ix]
 return -nn.log_softmax(lp+.1*z,axis=-1)[target]
def pred(m,t,y,r,p,indices):
 global fwd
 m.eval();ix=ix_for(t);direct=[];res=[];tv=[]
 for i in indices:
  a=[];b=[]
  for shift in (0,1):
   x,lp,_,order,_=pack(t,y,r,p,i,shift)
   z=m(x)[0,-1,:].astype(mx.float32)[ix]
   q=mx.softmax(z);h=mx.softmax(lp+.1*z);mx.eval(q,h)
   qq=np.empty(4);hh=np.empty(4);qq[order]=q.tolist();hh[order]=h.tolist()
   a.append(qq);b.append(hh);fwd+=1
  direct.append(np.mean(a,0));res.append(np.mean(b,0));tv.append(float(np.abs(b[0]-b[1]).sum()/2))
 return np.array(direct),np.array(res),float(np.mean(tv))
def stat(y,r):return A.preds(y,r,w)
def scores(preds,y):return {k:R.metric(v,y) for k,v in preds.items()}
# Freeze source training & validation before parsing the downloaded target CSV.
y,r=R.source(R.trainnames);v,vr=R.source(R.valnames)
p=stat(y,r)['reward_linear'][:,30];vp=stat(v,vr)['reward_linear'][:,30]
tr=order_ids(len(y),'train-20261215',24);va=order_ids(len(v),'val-20261215',16)
mx.random.seed(20261215);m,t=load(str(B));add(m);m.train();ix=ix_for(t);initial=flat(m);mx.eval(list(initial.values()))
o=opt.Adam(learning_rate=1e-4);o.init(m.trainable_parameters());fun=nn.value_and_grad(m,loss)
logs=[];chain='0'*64
for step in range(12):
 g=None;ls=0.
 for i in tr[2*step:2*step+2]:
  for shift in (0,1):
   x,lp,k,order,ids=pack(t,y,r,p,i,shift)
   z,gr=fun(m,x,lp,k,ix);gr={a:b.astype(mx.float32) for a,b in tree_flatten(gr)};mx.eval(list(gr.values()))
   g=gr if g is None else {a:g[a]+gr[a] for a in g};mx.eval(list(g.values()));ls+=float(z.item())
   event=json.dumps([i,shift,hashlib.sha256(json.dumps(ids).encode()).hexdigest(),k,step+1],separators=(',',':'))
   chain=hashlib.sha256((chain+event).encode()).hexdigest()
 gt={a:(g[a]/4).astype(b.dtype) for a,b in flat(m).items()};o.update(m,tree_unflatten(list(gt.items())));mx.eval(m.parameters(),o.state)
 req(math.isfinite(ls),'finite');logs.append(ls/4);print('TRAIN',step+1,logs[-1],flush=True)
weights=flat(m);mx.save_safetensors(str(D/'new.safetensors'),weights);delta=diff(initial,weights);req(delta>0,'update');req(diff(weights,mx.load(str(D/'new.safetensors')))==0,'reload')
nh=sha(D/'new.safetensors');nparams=sum(z.size for z in weights.values());del m,o,fun,g,gr,gt,weights,initial;gc.collect();mx.clear_cache()
m,t=load(str(B));add(m);m.load_weights(list(mx.load(str(D/'new.safetensors')).items()),strict=False)
_,valnew,_=pred(m,t,v,vr,vp,va);val=scores({'prior':vp[va],'neural_residual':valnew},v[va,50])
selected=min(val,key=lambda k:(val[k]['nll'],k))
save('training.json',dict(params=nparams,updates=12,microbatches=48,train_people=24,val_people=16,losses=logs,chain=chain,max_weight_delta=delta,weights_sha=nh,base_sha=basehash,old_sha=oldhash,prior_sha=sha(W),val=val,selected=selected))
print('FROZEN',selected,nh,flush=True)
def external():
 req(sha(D/'external.csv')=='996f06f3275dcab2973d01f9d2a036244d9cb0618f90bcb3277b820ceb78b7c8','external bytes')
 groups={}
 with (D/'external.csv').open(newline='') as f:
  for row in csv.DictReader(f):
   # Only anonymous group key, trial index, action, observed reward, missing flag; never use demographics or other arms' payouts.
   k=(int(float(row['s_id'])),int(float(row['block'])));j=int(float(row['trial_id']))
   if 0<=j<90:
    d=groups.setdefault(k,{});req(j not in d,'duplicate trial')
    try:
     a=float(row['action']);b=float(row['reward']);miss=str(row['missed']).strip().lower()
     ok=miss in ('0','0.0','false') and a in (0,1,2,3) and 0<=b<=1
     d[j]=(int(a),b) if ok else None
    except ValueError:d[j]=None
 out=[]
 for i in sorted({i for i,b in groups}):
  bs=sorted(b for ii,b in groups if ii==i and len(groups[i,b])==90)
  if not bs:continue
  b=bs[0];g=groups[i,b]
  if any(g[j] is None for j in range(90)):continue
  out.append((i,[g[j][0] for j in range(90)],[g[j][1] for j in range(90)]))
 req(len(out)>0,'no eligible people')
 return np.array([z[1] for z in out]),np.array([z[2] for z in out]),[z[0] for z in out],len({i for i,b in groups})
ey,er,ids,alln=external(); print('EXTERNAL',len(ey),alln,flush=True)
# Chunk the previous 81-component implementation to bound peak RAM.
out={}
for a in range(0,len(ey),32):
 q=stat(ey[a:a+32],er[a:a+32])
 for k in ('markov','reward_hybrid','reward_linear','reward_hybrid_temp_0.8','constant_linear','constant_hybrid','reward_mlp'):
  out.setdefault(k,[]).append(q[k])
out={k:np.concatenate(v) for k,v in out.items()};out['uniform']=np.full_like(out['markov'],.25)
full=scores(out,ey[:,20:]);rng=np.random.default_rng(20261215);boot=rng.integers(len(ey),size=(2000,len(ey)))
def contrast(a,b,y,boot):
 d=R.loss(a,y)-R.loss(b,y)
 if d.ndim>1:d=d.mean(1)
 return [float(d.mean()),*np.quantile(d[boot].mean(1),[.025,.975]).tolist()]
ci={k+'-markov':contrast(out[k],out['markov'],ey[:,20:],boot) for k in ('reward_linear','reward_hybrid','constant_linear')}
audit=max(abs(full[k][j]-A.independent_score(q,ey[:,20:])[j]) for k,q in out.items() for j in full[k])
req(audit<1e-9,'audit')
test=sorted(range(len(ids)),key=lambda i:hashlib.sha256(f'target-20261215:{ids[i]}'.encode()).hexdigest())[:32];ep=out['reward_linear'][:,30]
native={k:q[test,30] for k,q in out.items()}
native['new_direct'],native['new_residual'],newtv=pred(m,t,ey,er,ep,test);del m,t;gc.collect();mx.clear_cache()
for name,path in [('base',None),('old_manager',OLD)]:
 m,t=load(str(B),adapter_path=str(path) if path else None);native[name+'_direct'],native[name+'_residual'],_=pred(m,t,ey,er,ep,test);del m,t;gc.collect();mx.clear_cache()
native['val_selected']=native['new_residual'] if selected=='neural_residual' else native['reward_linear']
ny=ey[test,50];ns=scores(native,ny);bi=rng.integers(len(test),size=(2000,len(test)))
nc={k+'-linear':contrast(native[k],native['reward_linear'],ny,bi) for k in ('new_residual','base_residual','old_manager_residual','val_selected')}
na=max(abs(ns[k][j]-A.independent_score(q,ny)[j]) for k,q in native.items() for j in ns[k])
req(na<1e-9,'native audit')
save('receipt.json',dict(status='PARTIAL_CROSS_TASK_NO_PROMOTION',external_n=len(ey),external_total_ids=alln,external_trials=int(ey[:,20:].size),full=full,contrasts=ci,native_n=len(test),native=ns,native_contrasts=nc,native_forwards=fwd,train_forwards=48,validation_forwards=32,new_residual_rotation_tv=newtv,scalar_max_error=max(audit,na),scalar_metrics=4*(len(full)+len(ns)),weights_sha=nh,selected=selected,seconds=time.monotonic()-start,peak_gb=mx.get_peak_memory()/1e9,external_sha=sha(D/'external.csv'),source_sha=sha(R.ZP),protocol_sha=sha(D/'protocol.md'),script_sha=sha(D/'transfer.py')))
print('FINAL', (D/'receipt.json').read_text(),flush=True)

