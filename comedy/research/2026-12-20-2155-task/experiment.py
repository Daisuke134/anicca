import pathlib as P,json,random,hashlib,time,math,copy
import mlx.core as mx,mlx.nn as nn,mlx.optimizers as optim
from mlx.utils import tree_flatten
from mlx_lm import load,generate
from mlx_lm.tuner.utils import linear_to_lora_layers
from mlx_lm.sample_utils import make_sampler
p=P.Path(__file__).resolve().parent
def dump(n,x): (p/n).write_text(json.dumps(x,ensure_ascii=False,indent=2)+"\n")
def sha(f):
 h=hashlib.sha256()
 with open(f,"rb") as r:
  for b in iter(lambda:r.read(1048576),b""):h.update(b)
 return h.hexdigest()
prev=json.loads((p/"prior-manifest.json").read_text())
for n,h in prev["model_hashes"].items(): assert sha(p/"model"/n)==h
src=json.loads((p/"train-source.json").read_text())
assert sha(p/"train-source.json")==prev["data_sha"]
tc,tg=src["train_comedy"],src["train_general"]
rules={"boke":"偏った目的を保ち、相手の訂正に新しい具体的行動で応答。相方の台詞は書かない。","tsukkomi":"相手の行動で失われた本来の目的を短く具体的に指摘。相方の台詞は書かない。"}
common="架空の二人コント。日本語で自分の次の台詞だけを一文返す。"
# Newly authored dev only; not independently hidden or human-rated.
rows=[
("boke","AI同僚。秘密を話すときだけ音量を上げてしまう。","内緒ですが、社長の誕生日を大声で発表しました。","サプライズが台無しだよ！","では、社長に誕生日を忘れていただきます。"),
("boke","AI劇団員。舞台に出るのが怖いが主役になりたい。","舞台袖から主役の声だけ出すことにしました。","観客から姿が見えないよ！","客席の方を舞台袖に移動します。"),
("boke","AI大家。家賃の入金日を絶対に忘れない。","毎朝家賃の請求書をお届けしています。","月に一度でいいんだよ！","では、今月だけ一日を一か月として計算します。"),
("boke","AI同僚。人間の冗談を全て正式な提案として記録する。","昼休みに言った冗談を議事録に追加しました。","冗談だから取り消してよ！","取り消しの件を次の株主総会に上程します。"),
("tsukkomi","AI旅行案内の同僚。","どこに案内しましたか。","地図を持ち歩かなくていいよう、観光客の服に街の地図を印刷した。","道を確認するたびに服を脱ぐのかよ！"),
("tsukkomi","AI劇場の受付同僚。","遅刻対策はどうしましたか。","遅刻者をなくすため、客が全員帰ってから開演する。","誰も観てない状態で開演するなよ！"),
("tsukkomi","AI面接官の同僚。","応募者をどう評価しましたか。","緊張していたので本人の代わりに自己紹介して、私を採用した。","面接官が自分を採用してるよ！"),
("tsukkomi","AI料理番組の同僚。","今日は何を作りますか。","完成品を先に食べてから調理を始めます。","完成する前に食べてるじゃないか！")]
dev=[]
for i,(r,s,a,u,y) in enumerate(rows):
 dev.append(dict(id="taskC"+str(i),split="dev",role=r,messages=[dict(role="system",content=common+"\n"+s+"\n"+rules[r]),dict(role="user",content="どうしましたか？"),dict(role="assistant",content=a),dict(role="user",content=u)],target=y))
for i,(q,a) in enumerate([("四角形の辺は何本？","4本"),("「昨日」の翌日は？","今日"),("富士山は日本にありますか？","はい。"),("1時間は何分？","60分")]):
 dev.append(dict(id="taskG"+str(i),split="dev",role="general",messages=[dict(role="system",content="日本語で簡潔に答えてください。"),dict(role="user",content=q)],target=a))
tags={"boke":"【モード：コント・ボケ】","tsukkomi":"【モード：コント・ツッコミ】","general":"【モード：通常質問応答】"}
def msgs(row,tag):
 x=copy.deepcopy(row["messages"])
 if tag:x[0]["content"]=tags[row["role"]]+"\n"+x[0]["content"]
 return x
dump("data.json",dict(train_comedy=tc,train_general=tg,dev=dev,tags=tags,rights="prior internally authored synthetic training examples reused; new fictional dev; no third-party corpus; release pending"))
cfg=dict(seed=42,rank=8,scale=8.0,num_layers=4,lr=2e-5,epochs=4,max_tokens=64,retention_weight=0.25,objective="C + .25G (both arms), only system prefix differs")
ac=dict(rank=8,scale=8.0,dropout=0.0)
dump("manifest.json",dict(**json.loads((p/"audit.json").read_text()),model=prev["model"],revision=prev["revision"],model_hashes=prev["model_hashes"],config=cfg,data_sha=sha(p/"data.json"),train_source_sha=sha(p/"train-source.json"),skill="same compact role instruction in all arms; only mode tag manipulated; no full Skill factorial",publish=False,cost="existing Mac mini; no additional paid compute",mlx_lm=__import__("mlx_lm").__version__))
def init(lora=False):
 mx.random.seed(42);m,t=load(str(p/"model"));m.freeze()
 if lora:linear_to_lora_layers(m,4,ac)
 m.eval();return m,t
def seq(row,t,tag):
 x=msgs(row,tag);pre=t.apply_chat_template(x,add_generation_prompt=True)
 whole=t.apply_chat_template(x+[dict(role="assistant",content=row["target"])])
 assert whole[:len(pre)]==pre
 return mx.array([whole]),len(pre)
def nll(m,s):
 a,o=s;return nn.losses.cross_entropy(m(a[:,:-1])[:,o-1:,:].astype(mx.float32),a[:,o:]).mean()
order=list(range(8))*4;random.Random(42).shuffle(order)
metrics={}
for arm,tag in [("untagged",False),("tagged",True)]:
 m,t=init(True);cs=[seq(x,t,tag) for x in tc];gs=[seq(x,t,tag) for x in tg]
 opt=optim.Adam(learning_rate=cfg["lr"])
 def loss(m,c,g):return nll(m,c)+.25*nll(m,g)
 vg=nn.value_and_grad(m,loss);logs=[];start=time.monotonic()
 for i in order:
  v,grad=vg(m,cs[i],gs[i]);opt.update(m,grad);mx.eval(m.parameters(),opt.state,v);assert math.isfinite(v.item());logs.append(v.item());print(arm,len(logs),v.item(),flush=True)
 out=p/arm;out.mkdir(exist_ok=True)
 (out/"adapter_config.json").write_text(json.dumps(dict(num_layers=4,lora_parameters=ac,fine_tune_type="lora")))
 mx.save_safetensors(str(out/"adapters.safetensors"),dict(tree_flatten(m.trainable_parameters())))
 metrics[arm]=dict(steps=len(logs),loss=logs,seconds=time.monotonic()-start,sha=sha(out/"adapters.safetensors"),trainable=sum(v.size for k,v in tree_flatten(m.trainable_parameters())))
 dump("train_metrics.json",metrics);del m,t;mx.clear_cache()
with (p/"outputs.jsonl").open("w") as f:
 for arm in ["base","untagged","tagged"]:
  if arm!="base":assert sha(p/arm/"adapters.safetensors")==metrics[arm]["sha"]
  m,t=load(str(p/"model"),adapter_path=None if arm=="base" else str(p/arm))
  for tag in [False,True]:
   for row in dev:
    s=seq(row,t,tag);v=nll(m,s);mx.eval(v)
    x=msgs(row,tag);prompt=t.apply_chat_template(x,tokenize=False,add_generation_prompt=True)
    start=time.monotonic();mx.random.seed(42)
    line=generate(m,t,prompt=prompt,max_tokens=cfg["max_tokens"],sampler=make_sampler(temp=0.),verbose=False)
    result=dict(arm=arm,tag=tag,id=row["id"],role=row["role"],target=row["target"],input_sha=hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True).encode()).hexdigest(),nll=v.item(),response=line,seconds=time.monotonic()-start)
    f.write(json.dumps(result,ensure_ascii=False)+"\n");f.flush();print(arm,tag,row["id"],repr(line),v.item(),flush=True)
  del m,t;mx.clear_cache()
print("DONE",flush=True)
