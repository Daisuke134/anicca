# Reuse exact input construction and integrity helpers from the reviewed previous script.
from pathlib import Path
import time
D=Path(__file__).resolve().parent
prior=(D/"prior_native.py").read_text()
exec(compile(prior.split('print("source and splits verified; hashing base"')[0],str(D/"prior_native.py"),"exec"))
from mlx.utils import tree_unflatten
start=time.monotonic()
req(hf(B/"model.safetensors")=="a2692112b3ca3521ecc90ceb97af325f78ac69a77c3fbc0f77260cbae8928c36","base")
req(mx.distributed.init().size()==1,"single rank")
cfg={"num_layers":1,"fine_tune_type":"lora","lora_parameters":{"rank":2,"scale":4.0,"dropout":0.0,"keys":["self_attn.q_proj","self_attn.v_proj"]}}
def new():
 mx.random.seed(20261214)
 m,t=load(str(B));m.freeze();linear_to_lora_layers(m,1,cfg["lora_parameters"])
 return m,t
def flat(m):return dict(tree_flatten(m.trainable_parameters()))
def maxdiff(a,b):
 req(set(a)==set(b),"keys")
 return max(float(mx.max(mx.abs(a[k].astype(mx.float32)-b[k].astype(mx.float32))).item()) for k in a)
m,t=new()
examples=[]
for p,q,f in trainkeys:
 req(splits[p]=="train" and q in tq,"contributor")
 examples.append({"messages":[{"role":"user","content":prompt(p,q,f)},{"role":"assistant","content":"A" if bool(y(p,q,h))!=f else "B"}]})
chat=ChatDataset(examples,t,mask_prompt=True)
records=[(list(map(int,a)),int(b)) for a,b in (chat.process(x) for x in examples)]
req(all(0<b<len(a)<=512 for a,b in records),"length")
class Traced:
 def __init__(self):self.access=[]
 def __len__(self):return len(records)
 def __getitem__(self,i):self.access.append(i);return records[i]
ds=Traced()
schedule=[]
for batch,lengths in T.iterate_batches(ds,1,512,loop=False,seed=20261214,comm_group=mx.distributed.init()):
 i=ds.access[-1];a,b=records[i];off,end=map(int,lengths.tolist()[0]);tok=batch.tolist()[0]
 req(off==b and end==len(a) and tok[:end]==a and all(v==0 for v in tok[end:]),"binding")
 mask=[int(off<=j<end) for j in range(1,len(tok))]
 req(sum(mask)==end-off>0,"mask")
 schedule.append((i,batch,lengths,sh(cj(tok)),sh(cj(mask)),sum(mask)))
 if len(schedule)==8:break
req(len(schedule)==8 and len({e[0] for e in schedule})==8,"schedule")
def strict_loss(model,batch,lengths):
 inputs=batch[:,:-1];targets=batch[:,1:];logits=model(inputs)
 steps=mx.arange(1,targets.shape[1]+1)
 mask=(steps>=lengths[:,0:1])&(steps<lengths[:,1:])
 n=mask.sum()
 return (nn.losses.cross_entropy(logits,targets)*mask).astype(mx.float32).sum()/n,n
def guard(cursor):
 req(type(cursor)==int and 0<=cursor<=len(schedule) and cursor%2==0,"resume boundary")
def train(m,o,name,lo,hi):
 guard(lo);guard(hi);req(hi>lo,"empty")
 observed=[];reports=[]
 def it(**kw):
  req(kw["comm_group"].size()==1 and kw["batch_size"]==1,"config")
  for i,b,l,th,mh,n in schedule[lo:hi]:
   observed.append({"i":i,"token":th,"mask":mh,"n":n})
   yield b,l
 class CB(TrainingCallback):
  def on_train_loss_report(self,info):reports.append({"iteration":int(info["iteration"]),"loss":float(info["train_loss"]),"tokens":int(info["trained_tokens"])})
 args=T.TrainingArgs(batch_size=1,iters=hi-lo,grad_accumulation_steps=2,max_seq_length=512,steps_per_report=2,steps_per_eval=99,steps_per_save=99,adapter_file=str(D/(name+".safetensors")),grad_checkpoint=False,clear_cache_threshold=0)
 before=int(o.step.item());T.train(m,o,ds,args=args,loss=strict_loss,iterate_batches=it,training_callback=CB())
 req(int(o.step.item())-before==(hi-lo)//2,"step")
 req(len(observed)==hi-lo and reports[-1]["tokens"]==sum(e["n"] for e in observed),"consumption")
 print(name,"done",flush=True)
 return {"start":lo,"end":hi,"step":int(o.step.item()),"observed":observed,"reports":reports}
def optimizer(m):
 o=opt.Adam(learning_rate=1e-4);o.init(m.trainable_parameters());return o
def cleanup():
 gc.collect();mx.clear_cache()
a=t.encode("A",add_special_tokens=False);b=t.encode("B",add_special_tokens=False);req(len(a)==len(b)==1 and a!=b,"labels")
ix=mx.array([a[0],b[0]])
def prob(z):
 v=mx.softmax(z.astype(mx.float32)[ix]);mx.eval(v);return float(v[0].item())
# Actual Gemma forward with block-causal mask via installed layer API.
def isolated(model,ids,boundary):
 inner=model.model;inputs=mx.array([ids]);h=inner.embed_tokens(inputs)*(inner.args.hidden_size**.5)
 j=mx.arange(len(ids));segment=(j>=boundary)
 mask=(j[:,None]>=j[None,:])&(segment[:,None]==segment[None,:])
 for layer in inner.layers:h=layer(h,mask,None)
 out=inner.embed_tokens.as_linear(inner.norm(h))
 return mx.tanh(out/model.final_logit_softcapping)*model.final_logit_softcapping
m.eval();packing=[]
for j in range(4):
 r0,o0=records[2*j];r1,o1=records[2*j+1]
 z0=m(mx.array([r1]))[0,o1-1,:]
 z1=m(mx.array([r0+r1]))[0,len(r0)+o1-1,:]
 z2=isolated(m,r0+r1,len(r0))[0,len(r0)+o1-1,:]
 p0,p1,p2=map(prob,[z0,z1,z2])
 packing.append({"naive_gap":abs(p0-p1),"isolated_gap":abs(p0-p2),"separate":p0,"naive":p1,"isolated":p2})
 print("packing",j,packing[-1],flush=True)
 req(all(math.isfinite(x) for x in [p0,p1,p2]),"finite")
# Development evaluation is loaded only after all weights frozen.
initial=flat(m);o=optimizer(m)
full=train(m,o,"full",0,8);fullweights=mx.load(str(D/"full.safetensors"))
del m,o;cleanup()
m,t=new();req(maxdiff(initial,flat(m))==0,"initial seed")
o=optimizer(m);part=train(m,o,"mid",0,4)
mx.save_safetensors(str(D/"adam_mid.safetensors"),dict(tree_flatten(o.state)))
midsha=hf(D/"mid.safetensors");adamsha=hf(D/"adam_mid.safetensors")
meta={"cursor":4,"optimizer_step":int(o.step.item()),"weights":midsha,"adam":adamsha,"schedule":sh(cj(part["observed"]))}
save("checkpoint_manifest.json",meta)
del m,o;cleanup()
m,t=new();req(hf(D/"mid.safetensors")==meta["weights"] and hf(D/"adam_mid.safetensors")==meta["adam"],"checkpoint digest")
m.load_weights(list(mx.load(str(D/"mid.safetensors")).items()),strict=False)
o=optimizer(m);o.state=tree_unflatten(list(mx.load(str(D/"adam_mid.safetensors")).items()));o.init(m.trainable_parameters())
req(int(o.step.item())==2,"adam restore")
resumed=train(m,o,"resumed",4,8);resumeweights=mx.load(str(D/"resumed.safetensors"))
delta=maxdiff(fullweights,resumeweights)
req(full["observed"]==part["observed"]+resumed["observed"],"sequence exact")
del m,o;cleanup()
m,t=new();m.load_weights(list(mx.load(str(D/"mid.safetensors")).items()),strict=False);o=optimizer(m)
reset=train(m,o,"reset_adam",4,8);resetweights=mx.load(str(D/"reset_adam.safetensors"))
resetdelta=maxdiff(fullweights,resetweights)
del m,o;cleanup()
try:guard(3);odd_rejected=False
except ValueError:odd_rejected=True
# Compare predictions from independently reloaded checkpoint weights and fixed held development examples.
req(hf(C/"wave4_response_label.csv")==expected["wave4_response_label.csv"],"eval hash")
labels=rows("wave4_response_label.csv",eq[:2])
Y=np.array([y(p,q,labels) for p,q,f in evalkeys[::2]])
def predict(m,t):
 m.eval();out=[]
 for p,q,f in evalkeys:
  ids=t.apply_chat_template([{"role":"user","content":prompt(p,q,f)}],add_generation_prompt=True,return_dict=False)
  z=m(mx.array([ids]))[0,-1,:];v=prob(z);out.append(1-v if f else v)
 return np.array(out)
def metrics(ps):
 p=np.clip(np.asarray(ps),1e-9,1-1e-9)
 return {"nll":float(np.mean(-Y*np.log(p)-(1-Y)*np.log1p(-p))),"brier":float(np.mean((p-Y)**2))}
def avg(p):return (p[::2]+p[1::2])/2
pred={}
m,t=load(str(B));pred["base"]=predict(m,t);m.freeze();linear_to_lora_layers(m,1,cfg["lora_parameters"])
for name in ["full","resumed","reset_adam"]:
 m.load_weights(list(mx.load(str(D/(name+".safetensors"))).items()),strict=False);pred[name]=predict(m,t)
pop=np.mean([y(p,q,h) for p in tr for q in tq]);personal=[(sum(y(p,q,h) for q in support)+4*pop)/7 for p,q,f in evalkeys[::2]]
scores={k:metrics(avg(p)) for k,p in pred.items()};scores.update({"uniform":metrics([.5]*len(Y)),"population":metrics([pop]*len(Y)),"personal":metrics(personal)})
probdelta=float(np.max(np.abs(pred["full"]-pred["resumed"])))
resetprob=float(np.max(np.abs(pred["full"]-pred["reset_adam"])))
receipt={"status":"PARTIAL_DEVELOPMENT_NO_PROMOTION","source_revision":"ae844ad12168c18d604fad0f68e1de8041cc23bf","prior_script_sha256":hf(D/"prior_native.py"),"protocol_sha256":hf(D/"protocol.md"),"script_sha256":hf(D/"resume.py"),"base_sha256":hf(B/"model.safetensors"),"trainer_source_sha256":hf(Path(inspect.getfile(T))),"device":str(mx.default_device()),"mlx":md.version("mlx"),"mlx_lm":md.version("mlx-lm"),"trainable_parameters":sum(v.size for v in fullweights.values()),"microbatches_total":20,"optimizer_updates_total":10,"full_step":full["step"],"resumed_step":resumed["step"],"weights_only_step":reset["step"],"schedule_exact":True,"strict_targets_per_arm":sum(e["n"] for e in full["observed"]),"mid_boundary_rejected":odd_rejected,"full_resume_max_weight_delta":delta,"weights_only_max_weight_delta":resetdelta,"full_resume_max_prob_delta":probdelta,"weights_only_max_prob_delta":resetprob,"resume_gate":bool(delta<=1e-5 and probdelta<=1e-4 and odd_rejected),"packing":packing,"packing_gate":max(x["isolated_gap"] for x in packing)<=.01,"packing_training":False,"eval_cases":len(Y),"eval_forwards":len(evalkeys)*4,"scores":scores,"weights_sha256":{name:hf(D/(name+".safetensors")) for name in ["full","mid","resumed","reset_adam","adam_mid"]},"seconds":time.monotonic()-start,"peak_memory_gb":mx.get_peak_memory()/1e9,"limitations":"Fixed prior development data; not independent or Manager champion; single rank, dropout zero, fixed schedule, Adam constant LR; no stochastic RNG, mid-update resume, packed training, or general distributed proof."}
save("private_log.json",{"full":full,"part":part,"resumed":resumed,"reset":reset})
save("receipt.json",receipt);print("FINAL",json.dumps(receipt),flush=True)
