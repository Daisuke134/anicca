from pathlib import Path
D=Path(__file__).resolve().parent
prior=(D/"prior_native.py").read_text()
exec(compile(prior.split('print("source and splits verified; hashing base"')[0],str(D/"prior_native.py"),"exec"))
from mlx.utils import tree_unflatten
start=time.monotonic()
req(hf(B/"model.safetensors")=="a2692112b3ca3521ecc90ceb97af325f78ac69a77c3fbc0f77260cbae8928c36","base hash")
req(mx.default_device()==mx.gpu and mx.distributed.init().size()==1,"GPU and single rank")
cfg={"num_layers":1,"fine_tune_type":"lora","lora_parameters":{"rank":2,"scale":4.0,"dropout":0.0,"keys":["self_attn.q_proj","self_attn.v_proj"]}}
def new():
 mx.random.seed(20261214);m,t=load(str(B));m.freeze();linear_to_lora_layers(m,1,cfg["lora_parameters"]);return m,t
def flat(m):return dict(tree_flatten(m.trainable_parameters()))
def diff(a,b):return max(float(mx.max(mx.abs(a[k].astype(mx.float32)-b[k].astype(mx.float32))).item()) for k in a)
m,t=new()
a=t.encode("A",add_special_tokens=False);b=t.encode("B",add_special_tokens=False)
req(len(a)==len(b)==1 and a!=b,"labels")
ix=mx.array([a[0],b[0]])
examples=[]
for p,q,f in trainkeys:
 req(splits[p]=="train" and q in tq and set(support).isdisjoint(eq+vq),"contributor")
 examples.append({"messages":[{"role":"user","content":prompt(p,q,f)},{"role":"assistant","content":"A" if bool(y(p,q,h))!=f else "B"}]})
chat=ChatDataset(examples,t,mask_prompt=True)
records=[]
for i,(ids,off) in enumerate(chat.process(x) for x in examples):
 ids=list(map(int,ids));off=int(off)
 req(0<off<len(ids)<=512,"length")
 p,q,f=trainkeys[i]
 pref=t.apply_chat_template([{"role":"user","content":prompt(p,q,f)}],add_generation_prompt=True,return_dict=False)
 req(ids[:off]==list(pref) and ids[off]==(a[0] if bool(y(p,q,h))!=f else b[0]),"label binding")
 end=off+1 if (i//2)%2==0 else len(ids)
 records.append((ids,off,end))
def batch(indices):
 n=max(len(records[i][0]) for i in indices)
 xs=[];ms=[];offs=[]
 for i in indices:
  ids,o,e=records[i];xs.append(ids+[0]*(n-len(ids)));ms.append([int(o<=j<e) for j in range(1,n)]);offs.append(o-1)
 return mx.array(xs),mx.array(ms),mx.array(offs),sum(map(sum,ms))
def loss_sum(model,x,mask,offs):
 z=model(x[:,:-1]).astype(mx.float32)
 return (nn.losses.cross_entropy(z,x[:,1:])*mask).sum()
def paired_loss(model,x,mask,offs,den,lam):
 z=model(x[:,:-1]).astype(mx.float32)
 ce=(nn.losses.cross_entropy(z,x[:,1:])*mask).sum()/den
 # Semantic order is [original option 0, original option 1] in both rows.
 log0=nn.log_softmax(z[0,offs[0],:][ix],axis=-1)
 log1=nn.log_softmax(z[1,offs[1],:][ix[::-1]],axis=-1)
 kl=.5*mx.sum((mx.exp(log0)-mx.exp(log1))*(log0-log1))
 return ce+lam*kl/2
def castg(g):
 return {k:v.astype(mx.float32) for k,v in tree_flatten(g)}
def plus(a,b):
 return {k:a[k]+b[k] for k in a}
def scale(a,s):return {k:v*s for k,v in a.items()}
def realize(a):mx.eval(list(a.values()));return a
def norm(a):return math.sqrt(sum(float(mx.sum(v*v).item()) for v in a.values()))
def compare(a,b):
 d=plus(a,scale(b,-1));return {"relative_l2":norm(d)/max(norm(b),1e-30),"max_abs":max(float(mx.max(mx.abs(v)).item()) for v in d.values())}
# Actual full-batch vs split gradient on uneven supervision.
f=nn.value_and_grad(m,loss_sum)
x1,m1,o1,n1=batch([0]);x2,m2,o2,n2=batch([2]);xx,mm,oo,nt=batch([0,2]);req(n1!=n2 and nt==n1+n2,"unequal")
v1,g1=f(m,x1,m1,o1);g1=realize(castg(g1));v2,g2=f(m,x2,m2,o2);g2=realize(castg(g2));vv,gg=f(m,xx,mm,oo);gg=realize(scale(castg(gg),1/nt))
weighted=realize(scale(plus(g1,g2),1/nt));equal=realize(scale(plus(scale(g1,1/n1),scale(g2,1/n2)),.5))
diagnostic={"target_counts":[n1,n2],"joint_loss":float(vv.item())/nt,"weighted_loss":float((v1+v2).item())/nt,"equal_loss":.5*(float(v1.item())/n1+float(v2.item())/n2),"weighted":compare(weighted,gg),"equal":compare(equal,gg)}
diagnostic["gate"]=diagnostic["weighted"]["relative_l2"]<=.02 and diagnostic["weighted"]["relative_l2"]<diagnostic["equal"]["relative_l2"]
print("GRADIENT",diagnostic,flush=True)
save("diagnostic.json",diagnostic)
initial=realize(flat(m))
del g1,g2,gg,weighted,equal,f,m;gc.collect();mx.clear_cache()
private={}
training={}
for name,lam in [("ce_only",0.),("invariant",1.)]:
 m,t=new();req(diff(initial,flat(m))==0,"same initialization");m.train()
 o=opt.Adam(learning_rate=1e-4);o.init(m.trainable_parameters())
 f=nn.value_and_grad(m,paired_loss);reports=[];events=[];chain="0"*64
 for step in range(4):
  pairs=[2*step,2*step+1];bs=[batch([2*j,2*j+1]) for j in pairs];den=sum(b[3] for b in bs);g=None;ls=0
  for j,(xx,mm,oo,n) in zip(pairs,bs):
   v,gr=f(m,xx,mm,oo,den,lam);gr=realize(castg(gr));ls+=float(v.item());g=gr if g is None else realize(plus(g,gr))
   p,q,_=trainkeys[2*j];event={"pair_index":j,"pid":p,"qid":q,"tokens":n,"tokens_sha":sh(cj(xx.tolist())),"mask_sha":sh(cj(mm.tolist())),"update":step+1}
   chain=sh(cj([chain,event]));event["chain"]=chain;events.append(event)
  req(math.isfinite(ls) and math.isfinite(norm(g)),"finite gradient")
  # restore native parameter dtypes before update
  gt={k:g[k].astype(v.dtype) for k,v in flat(m).items()}
  o.update(m,tree_unflatten(list(gt.items())));mx.eval(m.parameters(),o.state)
  reports.append({"step":step+1,"loss":ls,"targets":den,"gradient_norm":norm(g)})
  print(name, reports[-1],flush=True)
 req(int(o.step.item())==4,"optimizer")
 w=flat(m);mx.save_safetensors(str(D/(name+".safetensors")),w)
 loaded=mx.load(str(D/(name+".safetensors")));req(diff(w,loaded)==0,"saved weights")
 training[name]={"updates":4,"pairs":len(events),"targets":sum(e["tokens"] for e in events),"chain":chain,"weights_sha256":hf(D/(name+".safetensors")),"max_weight_delta":diff(initial,w),"reports":reports}
 private[name]=events
 del m,o,f,g,w,loaded;gc.collect();mx.clear_cache()
req([e["tokens_sha"] for e in private["ce_only"]]==[e["tokens_sha"] for e in private["invariant"]],"same schedule")
save("private_log.json",private);save("training.json",training)
# Evaluation access begins only after both checkpoints are frozen.
req(hf(C/"wave4_response_label.csv")==expected["wave4_response_label.csv"],"eval hash")
labels=rows("wave4_response_label.csv",eq[:2])
Y=np.array([y(p,q,labels) for p,q,f in evalkeys[::2]])
def predict(m,t):
 m.eval();out=[]
 for p,q,f in evalkeys:
  ids=t.apply_chat_template([{"role":"user","content":prompt(p,q,f)}],add_generation_prompt=True,return_dict=False)
  z=m(mx.array([ids]))[0,-1,:];v=float(mx.softmax(z.astype(mx.float32)[ix])[0].item());out.append(1-v if f else v)
 return np.array(out)
def avg(p):return (p[::2]+p[1::2])/2
def losses(p):p=np.clip(p,1e-9,1-1e-9);return -Y*np.log(p)-(1-Y)*np.log1p(-p)
def metrics(p):return {"nll":float(losses(p).mean()),"brier":float(((p-Y)**2).mean())}
m,t=load(str(B));pred={"base":predict(m,t)};m.freeze();linear_to_lora_layers(m,1,cfg["lora_parameters"])
for name in training:
 m.load_weights(list(mx.load(str(D/(name+".safetensors"))).items()),strict=False);pred[name]=predict(m,t)
pop=float(np.mean([y(p,q,h) for p in tr for q in tq]));personal=np.array([(sum(y(p,q,h) for q in support)+4*pop)/7 for p,q,f in evalkeys[::2]])
scores={k:{**metrics(avg(p)),"mean_gap":float(np.abs(p[::2]-p[1::2]).mean())} for k,p in pred.items()}
scores.update({"uniform":metrics(np.full(len(Y),.5)),"population":metrics(np.full(len(Y),pop)),"personal":metrics(personal)})
rng=np.random.default_rng(42);idx=rng.integers(0,len(Y),size=(4000,len(Y)))
contrasts={}
for a0,b0 in [("invariant","ce_only"),("invariant","base")]:
 d=losses(avg(pred[a0]))-losses(avg(pred[b0]));g=np.abs(pred[a0][::2]-pred[a0][1::2])-np.abs(pred[b0][::2]-pred[b0][1::2])
 contrasts[a0+"-"+b0]={"nll_delta":float(d.mean()),"nll_ci":np.quantile(d[idx].mean(1),[.025,.975]).tolist(),"gap_delta":float(g.mean()),"gap_ci":np.quantile(g[idx].mean(1),[.025,.975]).tolist()}
save("private_eval.json",{"labels":Y.tolist(),"predictions":{k:v.tolist() for k,v in pred.items()}})
r={"status":"PARTIAL_DEVELOPMENT_NO_PROMOTION","source_revision":"ae844ad12168c18d604fad0f68e1de8041cc23bf","source_hashes":expected,"prior_script_sha256":hf(D/"prior_native.py"),"protocol_sha256":hf(D/"protocol.md"),"script_sha256":hf(D/"invariant.py"),"base_sha256":hf(B/"model.safetensors"),"device":str(mx.default_device()),"mlx":md.version("mlx"),"mlx_lm":md.version("mlx-lm"),"trainable_parameters":sum(v.size for v in initial.values()),"diagnostic":diagnostic,"training":training,"scores":scores,"contrasts":contrasts,"eval_cases":len(Y),"eval_forwards":len(evalkeys)*3,"seconds":time.monotonic()-start,"peak_memory_gb":mx.get_peak_memory()/1e9,"limitations":"Previously used development cohort and questions; artificial variable supervision mask, fixed rank2/seed/order, no packed/distributed training, no historical or latest Manager proof, base pretraining unknown; custom MLX autodiff rather than stock T.train; no new independent data."}
save("receipt.json",r);print("FINAL",json.dumps(r),flush=True)
