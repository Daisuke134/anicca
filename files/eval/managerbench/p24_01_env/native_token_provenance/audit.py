# Independent scalar score and token-mask replay; no training, no model selection.
import pathlib,csv,json,hashlib,math,random,time,statistics,sys
from provenance import verify_snapshot
import mlx.core as mx
from mlx_lm import load
from mlx_lm.tuner import trainer as T
from mlx_lm.tuner.datasets import ChatDataset
from mlx_lm.tuner.utils import load_adapters
D=pathlib.Path(__file__).resolve().parent
C=pathlib.Path.home()/"halo-training/research-cache/twin-ae844ad"
B=pathlib.Path.home()/"halo-training/hf-clean/hub/models--mlx-community--gemma-2-2b-it/snapshots/dc6514a8ea1e44d4d0add8090093b5e8857ea435"
r=json.loads((D/"receipt.json").read_text())
log=json.loads((D/"batch_log.json").read_text())
def ck(x,msg):
 if not x:raise ValueError(msg)
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def sh(x):return hashlib.sha256(x).hexdigest()
def filehash(p):
 with open(p,"rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
ck(verify_snapshot(r,B)==7,"base snapshot")
ck(filehash(D/"adapter/adapters.safetensors")==r["weights_sha256"],"weight")
for f,v in r["source_hashes"].items():ck(filehash(C/f)==v,"data")
catalog={x["QuestionID"]:x for x in json.loads((C/"question_catalog.json").read_text()) if x["QuestionID"].startswith("QID9_") and int(x["QuestionID"].split("_")[1]) not in {2,12,18,31,36}}
qids=sorted(catalog,key=lambda q:sh(("latent-20261214:"+q).encode()))
support,trainq,validq,testq=qids[:3],qids[12:24],qids[24:29],qids[29:]
def read(f,cols):
 with (C/f).open() as fp:return {x["pid"].strip().removeprefix("pid_"):{q:x[q] for q in cols} for x in csv.DictReader(fp)}
hist=read("wave1_3_response_label.csv",support+trainq)
people=sorted(hist,key=lambda p:sh(("twin-env-v1:42:"+p).encode()))
train,valid,test=people[:1646],people[1646:1852],people[1852:]
def prompt(p,q,flip):
 opts=list(catalog[q]["Options"])
 if flip:opts.reverse()
 return "\n".join(["Predict this survey respondent's answer using their previous purchasing choices."]+[catalog[j]["QuestionText"]+" Answer: "+hist[p][j] for j in support]+[catalog[q]["QuestionText"],"A: "+opts[0],"B: "+opts[1],"Reply only A or B."])
def label(p,q,tab):return int(tab[p][q]==catalog[q]["Options"][0])
m,t=load(str(B))
a=t.encode("A",add_special_tokens=False);b=t.encode("B",add_special_tokens=False)
ck(len(a)==len(b)==1 and a!=b,"choice ids")
expected=[(p,trainq[i%2],f) for i,p in enumerate(train[:8]) for f in (False,True)]
last="0"*64; actual=0; original=0
for j,e in enumerate(log):
 p,q,f=expected[e["index"]]
 ck((p,q,f)==(e["pid"],e["qid"],e["flip"]),"contributor")
 text=prompt(p,q,f);answer="A" if bool(label(p,q,hist))!=f else "B"
 msg=[{"role":"user","content":text}]
 prefix=list(t.apply_chat_template(msg,add_generation_prompt=True,return_dict=False))
 full=list(t.apply_chat_template(msg+[{"role":"assistant","content":answer}],return_dict=False))
 ck(full[:len(prefix)]==prefix and full[len(prefix)]==(a if answer=="A" else b)[0],"answer token/prefix")
 n=1+32*((len(full)+31)//32)
 padded=full+[0]*(n-len(full));off=len(prefix)
 strict=[int(off<=k<len(full)) for k in range(1,n)]
 old=[int(off<=k<=len(full)) for k in range(1,n)]
 ck(e["token_sha256"]==sh(canon(padded)) and e["mask_sha256"]==sh(canon(strict)) and e["offset"]==off and e["length"]==len(full),"tensor")
 ck(e["step"]==j and e["previous"]==last and e["update_boundary"]==((j+1)%2==0),"order")
 actual+=sum(strict);original+=sum(old)
 last=sh(canon({k:v for k,v in e.items() if k!="chain"}));ck(last==e["chain"],"chain")
ck(last==r["chain"] and actual==r["strict_targets"] and original==r["native_default_targets"],"totals")
# Directly execute native loss with a 5-token row padded to 7 positions and uniform logits.
class Uniform:
 def __call__(self,x):return mx.zeros((x.shape[0],x.shape[1],8))
loss,n=T.default_loss(Uniform(),mx.array([[1,2,3,4,5,0,0]]),mx.array([[3,5]]))
ck(int(n.item())==3 and abs(float(loss.item())-math.log(8))<1e-5,"native padding fixture")
truth=read("wave4_response_label.csv",testq[:2])
pairs=[(p,testq[i%2]) for i,p in enumerate(test[:8])]
Y=[label(p,q,truth) for p,q in pairs]
def eval_model(model):
 model.eval();res=[]
 for p,q in pairs:
  vals=[]
  for f in (False,True):
   ids=t.apply_chat_template([{"role":"user","content":prompt(p,q,f)}],add_generation_prompt=True,return_dict=False)
   logits=model(mx.array([ids]))[0,-1,:].astype(mx.float32)
   u=float(logits[a[0]].item());v=float(logits[b[0]].item())
   z=1/(1+math.exp(v-u));vals.append(1-z if f else z)
  res.append(vals)
 return res
base=eval_model(m);m=load_adapters(m,str(D/"adapter"));adapt=eval_model(m)
mean=lambda x:sum(x)/len(x)
pop=mean([label(p,q,hist) for p in train for q in trainq])
probs={"uniform":[.5]*8,"population":[pop]*8,"personal":[(sum(label(p,q,hist) for q in support)+4*pop)/7 for p,q in pairs],"base":[mean(x) for x in base],"adapter":[mean(x) for x in adapt]}
def individual(y,p):return -math.log(p if y else 1-p)
metrics={k:{"nll":mean([individual(y,p) for y,p in zip(Y,pp)]),"brier":mean([(y-p)**2 for y,p in zip(Y,pp)]),"accuracy":mean([int((p>=.5)==bool(y)) for y,p in zip(Y,pp)])} for k,pp in probs.items()}
err=max(abs(metrics[k][f]-r["metrics"][k][f]) for k in metrics for f in metrics[k]);ck(err<1e-5,"scalar replay")
rng=random.Random(20261214)
def interval(k1,k2):
 dif=[individual(y,p)-individual(y,q) for y,p,q in zip(Y,probs[k1],probs[k2])]
 boot=sorted(mean([rng.choice(dif) for _ in dif]) for _ in range(4000))
 return {"mean":mean(dif),"p025":boot[100],"p975":boot[3899]}
out={"status":"PASS_scoped","source_hashes_verified":3,"adapter_hash_verified":True,"answer_token_prefix_replays":len(log),"strict_targets":actual,"native_default_targets":original,"native_padding_fixture_targets":int(n.item()),"fixture_strict_targets":2,"score_replay_cases":len(Y),"new_forwards":32,"max_scalar_score_error":err,"paired_bootstrap_4000":{"adapter_minus_base":interval("adapter","base"),"adapter_minus_uniform":interval("adapter","uniform")},"limitations":"same eight development cases; conditional person-only bootstrap, two questions, not independent external evaluator/held study; shared source tokenizer; no optimizer replay"}
(D/"audit.json").write_bytes(canon(out)+b"\n")
print(json.dumps(out),flush=True)

