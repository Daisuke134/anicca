import csv, json, pathlib, hashlib, math, os, sys, time, gc, inspect, importlib.metadata as md
from provenance import encode_manifest
import numpy as np
import mlx.core as mx
import mlx.nn as nn
import mlx.optimizers as opt
from mlx.utils import tree_flatten
from mlx_lm import load
from mlx_lm.tuner import trainer as T
from mlx_lm.tuner.datasets import ChatDataset
from mlx_lm.tuner.utils import linear_to_lora_layers, load_adapters
from mlx_lm.tuner.callbacks import TrainingCallback
D=pathlib.Path(__file__).resolve().parent
C=pathlib.Path.home()/"halo-training/research-cache/twin-ae844ad"
B=pathlib.Path.home()/"halo-training/hf-clean/hub/models--mlx-community--gemma-2-2b-it/snapshots/dc6514a8ea1e44d4d0add8090093b5e8857ea435"
def req(ok,msg):
 if not ok: raise ValueError(msg)
def cj(x): return json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def sh(b): return hashlib.sha256(b).hexdigest()
def hf(p):
 h=hashlib.sha256()
 with open(p,"rb") as f:
  for b in iter(lambda:f.read(4*1024*1024),b""):h.update(b)
 return h.hexdigest()
def save(name,obj): (D/name).write_bytes(cj(obj)+b"\n")
def rj(name): return json.loads((D/name).read_text())
expected={"wave1_3_response_label.csv":"4d735be9e5f00d072d17be25029cef524de9ec383911a4acc44f0b64a9c5818c","wave4_response_label.csv":"02eb7eeff000406ff70c954565dada7a4a8d997c2f8152aec8d32a1e719e3681","question_catalog.json":"e72e305f0c7c83bb990e97de4c0cf2c718ead18cc197239b7feeb354c9ac1bef"}
req(all(hf(C/f)==expected[f] for f in ["wave1_3_response_label.csv","question_catalog.json"]),"source")
qs={q["QuestionID"]:q for q in json.loads((C/"question_catalog.json").read_text()) if q["QuestionID"].startswith("QID9_") and int(q["QuestionID"].split("_")[1]) not in {2,12,18,31,36}}
order=sorted(qs,key=lambda k:sh(("latent-20261214:"+k).encode()))
support,tq,vq,eq=order[:3],order[12:24],order[24:29],order[29:]
def rows(name,cols):
 out={}
 with open(C/name) as f:
  for r in csv.DictReader(f):
   p=r["pid"].strip().removeprefix("pid_")
   req(p not in out,"duplicate")
   out[p]={q:r[q] for q in cols}
 return out
h=rows("wave1_3_response_label.csv",support+tq)
pids=sorted(h,key=lambda p:sh(("twin-env-v1:42:"+p).encode()))
tr,va,te=pids[:1646],pids[1646:1852],pids[1852:]
splits={p:s for s,pp in zip(["train","validation","test"],[tr,va,te]) for p in pp}
req(sh(cj(splits))=="7415fcbcbcaa602c2e3ad47a5c1dc5350854ba35aa2b738470ecaa576eb5c769","split")
def y(p,q,table):
 o=qs[q]["Options"];v=table[p][q]
 req(len(o)==2 and v in o,"label")
 return int(v==o[0])
def prompt(p,q,flip):
 # Deliberately only purchasing questions/answers; no IDs or demographic data.
 lines=["Predict this survey respondent's answer using their previous purchasing choices."]
 for j in support:
  lines.append(qs[j]["QuestionText"]+" Answer: "+h[p][j])
 o=qs[q]["Options"]; opts=o[::-1] if flip else o
 lines += [qs[q]["QuestionText"],"A: "+opts[0],"B: "+opts[1],"Reply only A or B."]
 return "\n".join(lines)
# Fixed protocol before first model load. One question per person, two label orders.
trainkeys=[(p,tq[i%2],flip) for i,p in enumerate(tr[:8]) for flip in (False,True)]
evalkeys=[(p,eq[i%2],flip) for i,p in enumerate(te[:8]) for flip in (False,True)]
req(set(tr).isdisjoint(te) and set(support+tq).isdisjoint(eq+vq),"holdout")
print("source and splits verified; hashing base",flush=True)
base_files={p.name:hf(p) for p in sorted(B.iterdir()) if p.is_file()}
req(base_files["model.safetensors"]=="a2692112b3ca3521ecc90ceb97af325f78ac69a77c3fbc0f77260cbae8928c36","base hash")
mx.random.seed(20261214);np.random.seed(20261214)
req(mx.distributed.init().size()==1,"single rank required")
start=time.monotonic()
m,t=load(str(B))
print("base loaded",flush=True)
cfg={"num_layers":1,"fine_tune_type":"lora","lora_parameters":{"rank":2,"scale":4.0,"dropout":0.0,"keys":["self_attn.q_proj","self_attn.v_proj"]}}
m.freeze();linear_to_lora_layers(m,cfg["num_layers"],cfg["lora_parameters"])
w0={k:v.tolist() for k,v in tree_flatten(m.trainable_parameters())}
req(len(w0)==4,"expected four LoRA tensors")
(D/"adapter").mkdir(exist_ok=True)
(D/"adapter/adapter_config.json").write_bytes(cj(cfg))
examples=[]
for p,q,f in trainkeys:
 label="A" if bool(y(p,q,h))!=f else "B"
 examples.append({"messages":[{"role":"user","content":prompt(p,q,f)},{"role":"assistant","content":label}]})
chat=ChatDataset(examples,t,mask_prompt=True)
records=[chat.process(x) for x in examples]
records=[(list(map(int,a)),int(b)) for a,b in records]
for a,b in records:
 req(0<b<len(a)<=512,"mask/truncation")
# Native iterator uses dataset indexing for sort and actual samples. Capture the final
# accesses per yielded batch, and compare to the actual padded arrays before step().
class Traced:
 def __init__(self): self.access=[]
 def __len__(self):return len(records)
 def __getitem__(self,i):
  self.access.append(i);return records[i]
ds=Traced()
events=[];reports=[];prev="0"*64
def inspect_batch(batch,lengths,index,seq):
 tok=batch.tolist()[0]; off,end=map(int,lengths.tolist()[0])
 ref,ro=records[index]
 req(off==ro and end==len(ref) and tok[:end]==ref and all(v==0 for v in tok[end:]),"token binding")
 req(0<off<end<=len(tok),"empty or invalid mask")
 strict=[int(off<=j<end) for j in range(1,len(tok))]
 native=[int(off<=j<=end) for j in range(1,len(tok))]
 req(sum(strict)==end-off and sum(strict)>0,"mask count")
 p,q,f=trainkeys[index]
 req(splits[p]=="train" and q in tq and not set(support)&set(eq+vq),"contributor")
 return {"index":index,"pid":p,"qid":q,"flip":f,"step":seq,"optimizer_update":(seq+1)//2,"update_boundary":(seq+1)%2==0,"token_sha256":sh(cj(tok)),"offset":off,"length":end,"padded":len(tok),"mask_sha256":sh(cj(strict)),"strict_targets":sum(strict),"native_targets":sum(native)}
def audited_iterator(**kw):
 global prev
 req(kw["dataset"] is ds and kw["batch_size"]==1 and kw["comm_group"].size()==1,"unsupported dataset or rank")
 for batch,lengths in T.iterate_batches(**kw,seed=20261214):
  index=ds.access[-1]
  e=inspect_batch(batch,lengths,index,len(events))
  e["previous"]=prev;prev=sh(cj(e));events.append({**e,"chain":prev})
  yield batch,lengths
# Strict end is exclusive because targets are batch[:,1:], not the input.
def strict_loss(model,batch,lengths):
 inputs=batch[:,:-1];targets=batch[:,1:]
 logits=model(inputs)
 steps=mx.arange(1,targets.shape[1]+1)
 mask=(steps>=lengths[:,0:1])&(steps<lengths[:,1:])
 ce=nn.losses.cross_entropy(logits,targets)*mask
 n=mask.sum()
 return ce.astype(mx.float32).sum()/n,n
class CB(TrainingCallback):
 def on_train_loss_report(self,info):
  reports.append({k:float(info[k]) for k in ["iteration","train_loss","trained_tokens","peak_memory"]})
  print("progress",reports[-1],flush=True)
args=T.TrainingArgs(batch_size=1,iters=16,grad_accumulation_steps=2,max_seq_length=512,steps_per_report=2,steps_per_eval=99,steps_per_save=99,adapter_file=str(D/"adapter/adapters.safetensors"),grad_checkpoint=False,clear_cache_threshold=0)
optimizer=opt.Adam(learning_rate=1e-4)
print("training",len(records),"max token length",max(len(a) for a,b in records),flush=True)
T.train(m,optimizer,ds,args=args,loss=strict_loss,iterate_batches=audited_iterator,training_callback=CB())
req(len(events)==16 and len({e["index"] for e in events})==16,"batch coverage")
req(sum(e["update_boundary"] for e in events)==8,"optimizer boundaries")
req(int(optimizer.step.item())==8,"optimizer state")
req(int(reports[-1]["trained_tokens"])==sum(e["strict_targets"] for e in events),"native callback loss token count")
req(all(math.isfinite(r["train_loss"]) for r in reports),"finite training")
w1=dict(tree_flatten(m.trainable_parameters()))
diff=max(float(mx.max(mx.abs(v.astype(mx.float32)-mx.array(w0[k]).astype(mx.float32))).item()) for k,v in w1.items())
req(diff>0 and math.isfinite(diff),"weights unchanged or nonfinite")
# Independently re-tokenize each logged row, reconstruct native padding and strict mask.
def verify(log,chain):
 last="0"*64;seen=set()
 for j,e in enumerate(log):
  req(e["step"]==j and e["previous"]==last and e["index"] not in seen,"sequence")
  i=e["index"]; p,q,f=trainkeys[i];req((p,q,f)==(e["pid"],e["qid"],e["flip"]),"row binding")
  a,b=chat.process(examples[i]);a=list(map(int,a));b=int(b)
  n=min(512,1+32*((len(a)+31)//32))
  padded=a+[0]*(n-len(a))
  mask=[int(b<=k<len(a)) for k in range(1,n)]
  req(e["length"]==len(a) and e["padded"]==n and e["offset"]==b and e["token_sha256"]==sh(cj(padded)) and e["mask_sha256"]==sh(cj(mask)) and e["strict_targets"]==sum(mask),"re-tokenization")
  req(e["update_boundary"]==((j+1)%2==0) and e["optimizer_update"]==(j+1)//2,"update mapping")
  last=sh(cj({k:v for k,v in e.items() if k!="chain"}));req(e["chain"]==last,"chain");seen.add(i)
 req(len(seen)==16 and last==chain,"coverage/chain")
 return True
verify(events,prev)
tamper={}
for field,bad in [("token_sha256","0"*64),("mask_sha256","0"*64),("index",99),("update_boundary",True),("pid","not-a-training-row")]:
 a=[dict(e) for e in events];a[0][field]=bad
 try: verify(a,prev);tamper[field]=False
 except (ValueError,IndexError,KeyError):tamper[field]=True
req(all(tamper.values()),"tamper")
save("batch_log.json",events)
save("training_receipt.json",{"events":len(events),"optimizer_updates":int(optimizer.step.item()),"native_default_targets":sum(e["native_targets"] for e in events),"strict_targets":sum(e["strict_targets"] for e in events),"masked_padding_targets":sum(e["native_targets"]-e["strict_targets"] for e in events),"reports":reports,"max_weight_change":diff,"trainable_parameters":sum(v.size for v in w1.values()),"chain":prev,"tamper":tamper,"weights_sha256":hf(D/"adapter/adapters.safetensors"),"base_files_schema":2,"base_files":encode_manifest(base_files),"source_revision":"ae844ad12168c18d604fad0f68e1de8041cc23bf","source_hashes":expected,"trainer_source_sha256":hf(pathlib.Path(inspect.getfile(T))),"script_sha256":hf(D/"native.py"),"protocol_sha256":hf(D/"protocol.md"),"mlx":md.version("mlx"),"mlx_lm":md.version("mlx-lm"),"seconds":time.monotonic()-start})
print("training verified",rj("training_receipt.json"),flush=True)
# Fixed evaluation inputs; read Wave4 only now. No selection/retraining.
req(hf(C/"wave4_response_label.csv")==expected["wave4_response_label.csv"],"eval hash")
labels=rows("wave4_response_label.csv",eq[:2])
def score(model):
 model.eval()
 a=t.encode("A",add_special_tokens=False);b=t.encode("B",add_special_tokens=False)
 req(len(a)==len(b)==1 and a!=b,"answer tokens")
 out=[]
 for p,q,f in evalkeys:
  ids=t.apply_chat_template([{"role":"user","content":prompt(p,q,f)}],add_generation_prompt=True,return_dict=False)
  z=model(mx.array([ids]))[0,-1,:].astype(mx.float32);v=mx.softmax(z[mx.array([a[0],b[0]])]).tolist()
  out.append(float(v[1] if f else v[0]))
 return out
post=score(m)
del w1,m,optimizer;gc.collect();mx.clear_cache()
m,t=load(str(B));base=score(m);m=load_adapters(m,str(D/"adapter"));reload=score(m)
req(max(abs(a-b) for a,b in zip(post,reload))<1e-5,"reload mismatch")
Y=np.array([y(p,q,labels) for p,q,f in evalkeys[::2]])
pop=np.mean([y(p,q,h) for p in tr for q in tq])
personal=np.array([(sum(y(p,q,h) for q in support)+4*pop)/7 for p,q,f in evalkeys[::2]])
def metrics(P):
 P=np.asarray(P,dtype=float);Q=np.clip(P,1e-9,1-1e-9)
 return {"nll":float(np.mean(-Y*np.log(Q)-(1-Y)*np.log1p(-Q))),"brier":float(np.mean((P-Y)**2)),"accuracy":float(np.mean((P>=.5)==Y))}
def avg(x):return [(a+b)/2 for a,b in zip(x[::2],x[1::2])]
models={"uniform":metrics([.5]*len(Y)),"population":metrics([pop]*len(Y)),"personal":metrics(personal),"base":metrics(avg(base)),"adapter":metrics(avg(reload))}
receipt=rj("training_receipt.json")
receipt.update({"status":"PARTIAL_DEVELOPMENT_NO_PROMOTION","evaluation_people":8,"evaluation_questions":2,"evaluation_cases":8,"eval_forwards":48,"positive":int(Y.sum()),"metrics":models,"base_order_gap":float(np.mean(np.abs(np.array(base[::2])-np.array(base[1::2])))),"adapter_order_gap":float(np.mean(np.abs(np.array(reload[::2])-np.array(reload[1::2])))),"reload_max_probability_difference":max(abs(a-b) for a,b in zip(post,reload)),"elapsed_seconds":time.monotonic()-start,"device":str(mx.default_device()),"base_contamination":"unknown","packing":"not enabled","distributed":"single rank","resume":"not tested"})
save("receipt.json",receipt);print("FINAL",json.dumps(receipt),flush=True)

