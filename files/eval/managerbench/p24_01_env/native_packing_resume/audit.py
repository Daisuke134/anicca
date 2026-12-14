# Separate process: reconstruct schedule from fixed prior data, compare saved tensors,
# and rescore from fresh native inference using scalar math.
from pathlib import Path
D=Path(__file__).resolve().parent
exec(compile((D/"prior_native.py").read_text().split('print("source and splits verified; hashing base"')[0],str(D/"prior_native.py"),"exec"))
r=rj("receipt.json");log=rj("private_log.json");meta=rj("checkpoint_manifest.json")
req(r["prior_script_sha256"]==hf(D/"prior_native.py") and r["protocol_sha256"]==hf(D/"protocol.md") and r["script_sha256"]==hf(D/"resume.py"),"script binding")
req(hf(B/"model.safetensors")==r["base_sha256"],"base")
for k,d in r["weights_sha256"].items():req(hf(D/(k+".safetensors"))==d,"weight digest")
m,t=load(str(B));examples=[]
for p,q,f in trainkeys:
 req(p in tr and q in tq and q not in eq+vq,"heldout")
 examples.append({"messages":[{"role":"user","content":prompt(p,q,f)},{"role":"assistant","content":"A" if bool(y(p,q,h))!=f else "B"}]})
chat=ChatDataset(examples,t,mask_prompt=True)
rec=[(list(map(int,a)),int(b)) for a,b in (chat.process(x) for x in examples)]
def check(log,meta):
 exp=sorted(range(len(rec)),key=lambda i:len(rec[i][0]))
 perm=np.random.RandomState(20261214).permutation(len(exp))[:8]
 rows=[]
 for k in perm:
  i=exp[k];seq,o=rec[i];n=min(512,1+32*((len(seq)+31)//32));pad=seq+[0]*(n-len(seq))
  mask=[int(o<=j<len(seq)) for j in range(1,n)]
  rows.append({"i":i,"token":sh(cj(pad)),"mask":sh(cj(mask)),"n":sum(mask)})
 req(log["full"]["observed"]==rows and log["part"]["observed"]==rows[:4] and log["resumed"]["observed"]==rows[4:] and log["reset"]["observed"]==rows[4:],"schedule")
 req(meta["cursor"]==4 and meta["optimizer_step"]==2 and meta["schedule"]==sh(cj(rows[:4])) and meta["weights"]==hf(D/"mid.safetensors") and meta["adam"]==hf(D/"adam_mid.safetensors"),"manifest")
 req(int(mx.load(str(D/"adam_mid.safetensors"))["step"].item())==2,"step")
 req(sum(x["n"] for x in rows)==r["strict_targets_per_arm"],"tokens")
 return len(rows)
count=check(log,meta)
tamper={}
import copy
for k in ["cursor","schedule","adam","weights"]:
 x=copy.deepcopy(meta);x[k]=3 if k=="cursor" else "0"*64
 try:check(log,x);tamper[k]=False
 except ValueError:tamper[k]=True
for k in ["i","token","mask"]:
 x=copy.deepcopy(log);x["full"]["observed"][0][k]=99 if k=="i" else "0"*64
 try:check(x,meta);tamper[k]=False
 except ValueError:tamper[k]=True
req(all(tamper.values()),"tamper")
def delta(a,b):
 a=mx.load(str(D/(a+".safetensors")));b=mx.load(str(D/(b+".safetensors")))
 req(set(a)==set(b),"keys")
 return max(float(mx.max(mx.abs(a[k].astype(mx.float32)-b[k].astype(mx.float32))).item()) for k in a)
req(abs(delta("full","resumed")-r["full_resume_max_weight_delta"])<1e-12 and abs(delta("full","reset_adam")-r["weights_only_max_weight_delta"])<1e-12,"delta")
req(hf(C/"wave4_response_label.csv")==expected["wave4_response_label.csv"],"eval hash")
labels=rows("wave4_response_label.csv",eq[:2]);Y=[y(p,q,labels) for p,q,f in evalkeys[::2]]
cfg={"rank":2,"scale":4.0,"dropout":0.0,"keys":["self_attn.q_proj","self_attn.v_proj"]}
m.freeze();linear_to_lora_layers(m,1,cfg);m.eval()
a=t.encode("A",add_special_tokens=False)[0];b=t.encode("B",add_special_tokens=False)[0]
errors=[];pred={}
for name in ["full","resumed","reset_adam"]:
 m.load_weights(list(mx.load(str(D/(name+".safetensors"))).items()),strict=False)
 ps=[]
 for p,q,f in evalkeys:
  ids=t.apply_chat_template([{"role":"user","content":prompt(p,q,f)}],add_generation_prompt=True,return_dict=False)
  z=m(mx.array([ids]))[0,-1,:].astype(mx.float32)
  x=float(z[a].item());w=float(z[b].item());prob=1/(1+math.exp(w-x));ps.append(1-prob if f else prob)
 pred[name]=ps
 avg=[(x+y)/2 for x,y in zip(ps[::2],ps[1::2])]
 nll=sum(-math.log(max(1e-9,p if v else 1-p)) for p,v in zip(avg,Y))/len(Y)
 brier=sum((p-v)**2 for p,v in zip(avg,Y))/len(Y)
 errors.extend([abs(nll-r["scores"][name]["nll"]),abs(brier-r["scores"][name]["brier"])])
req(max(errors)<1e-6,"metrics")
out={"schedule_rows":count,"tamper":tamper,"checkpoint_sha256_verified":len(r["weights_sha256"]),"max_metric_error":max(errors),"independent_forwards":3*len(evalkeys),"resume_probability_delta":max(abs(x-y) for x,y in zip(pred["full"],pred["resumed"])),"note":"separate process and scalar score; shared tokenizer/model/runtime; not independent gradient replay"}
save("audit.json",out);print(json.dumps(out),flush=True)
