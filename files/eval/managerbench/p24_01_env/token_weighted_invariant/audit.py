from pathlib import Path
D=Path(__file__).resolve().parent
prior=(D/"prior_native.py").read_text()
exec(compile(prior.split('print("source and splits verified; hashing base"')[0],str(D/"prior_native.py"),"exec"))
r=rj("receipt.json");logs=rj("private_log.json");ev=rj("private_eval.json")
req(hf(D/"invariant.py")==r["script_sha256"] and hf(D/"protocol.md")==r["protocol_sha256"] and hf(D/"prior_native.py")==r["prior_script_sha256"],"files")
req(hf(B/"model.safetensors")==r["base_sha256"],"base")
m,t=load(str(B));a=t.encode("A",add_special_tokens=False);b=t.encode("B",add_special_tokens=False);req(len(a)==len(b)==1 and a!=b,"ids")
chat=ChatDataset([],t,mask_prompt=True)
recs=[]
for i,(p,q,f) in enumerate(trainkeys):
 label="A" if bool(y(p,q,h))!=f else "B"
 ids,off=chat.process({"messages":[{"role":"user","content":prompt(p,q,f)},{"role":"assistant","content":label}]})
 ids=list(map(int,ids));off=int(off)
 req(ids[off]==(a[0] if label=="A" else b[0]),"answer")
 recs.append((ids,off,off+1 if i//2%2==0 else len(ids)))
for name,events in logs.items():
 chain="0"*64;total=0
 req(len(events)==8 and r["training"][name]["updates"]==4,"count")
 for j,event in enumerate(events):
  p,q,f=trainkeys[2*j];req(event["pid"]==p and event["qid"]==q and splits[p]=="train" and q in tq,"provenance")
  rr=recs[2*j:2*j+2];n=max(len(ids) for ids,o,e in rr);xs=[ids+[0]*(n-len(ids)) for ids,o,e in rr];ms=[[int(o<=k<e) for k in range(1,n)] for ids,o,e in rr];nn=sum(map(sum,ms));total+=nn
  req(event["pair_index"]==j and event["update"]==j//2+1 and event["tokens"]==nn and event["tokens_sha"]==sh(cj(xs)) and event["mask_sha"]==sh(cj(ms)),"binding")
  chain=sh(cj([chain,{k:v for k,v in event.items() if k!="chain"}]));req(chain==event["chain"],"chain")
 req(total==r["training"][name]["targets"] and chain==r["training"][name]["chain"],"total")
 req(hf(D/(name+".safetensors"))==r["training"][name]["weights_sha256"],"weight bytes")
req(hf(C/"wave4_response_label.csv")==expected["wave4_response_label.csv"],"eval source")
labels=rows("wave4_response_label.csv",eq[:2]);Y=[y(p,q,labels) for p,q,f in evalkeys[::2]];req(Y==ev["labels"],"labels")
def predict(m):
 m.eval();out=[]
 for p,q,f in evalkeys:
  ids=t.apply_chat_template([{"role":"user","content":prompt(p,q,f)}],add_generation_prompt=True,return_dict=False)
  z=m(mx.array([ids]))[0,-1,:].astype(mx.float32)
  av,bv=float(z[a[0]].item()),float(z[b[0]].item())
  prob=1/(1+math.exp(bv-av));out.append(1-prob if f else prob)
 return out
pred={"base":predict(m)}
m.freeze();linear_to_lora_layers(m,1,{"rank":2,"scale":4.0,"dropout":0.0,"keys":["self_attn.q_proj","self_attn.v_proj"]})
for name in logs:
 m.load_weights(list(mx.load(str(D/(name+".safetensors"))).items()),strict=False);pred[name]=predict(m)
def score(v):
 ps=[max(1e-9,min(1-1e-9,(v[i]+v[i+1])/2)) for i in range(0,len(v),2)]
 return {"nll":sum(-y0*math.log(p)-(1-y0)*math.log1p(-p) for y0,p in zip(Y,ps))/len(Y),"brier":sum((y0-p)**2 for y0,p in zip(Y,ps))/len(Y),"mean_gap":sum(abs(v[i]-v[i+1]) for i in range(0,len(v),2))/len(Y)}
pd=max(abs(a-b) for k in pred for a,b in zip(pred[k],ev["predictions"][k]))
err=max(abs(v-r["scores"][k][j]) for k,p in pred.items() for j,v in score(p).items())
req(pd<1e-5 and err<1e-5,"reload scores")
save("audit.json",{"status":"PASS","verified_events":sum(map(len,logs.values())),"checked_checkpoints":len(logs),"native_forwards":sum(map(len,pred.values())),"max_prob_delta":pd,"max_metric_delta":err,"scope":"independent scalar probability/score, same MLX runtime and prior tokenizer; no independent neural optimizer replay"})
print((D/"audit.json").read_text(),flush=True)
