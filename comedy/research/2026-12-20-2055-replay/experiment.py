import pathlib as P,json,random,hashlib,time,math
import mlx.core as mx,mlx.nn as nn,mlx.optimizers as optim
from mlx.utils import tree_flatten
from mlx_lm import load,generate
from mlx_lm.tuner.utils import linear_to_lora_layers
from mlx_lm.sample_utils import make_sampler
p=P.Path(__file__).parent
def dump(n,x): (p/n).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def sha(f):
 h=hashlib.sha256()
 with open(f,'rb') as r:
  for b in iter(lambda:r.read(1048576),b''):h.update(b)
 return h.hexdigest()
hf=json.loads((p/'hf-manifest.json').read_text())
assert hf['sha']=='8b403126fc14f14cfc99bb4cfa72ecbc129ea677' and hf['cardData']['license']=='apache-2.0'
for x in hf['siblings']:
 f=p/'model'/x['rfilename']
 if f.is_file():
  assert f.stat().st_size==x['size']
  if x.get('lfs'):assert sha(f)==x['lfs']['sha256']
audit=json.loads((p/'audit.json').read_text())
rules={'boke':'偏った目的を保ち、相手の訂正に新しい具体的行動で応答。相方の台詞は書かない。','tsukkomi':'相手の行動で失われた本来の目的を短く具体的に指摘。相方の台詞は書かない。'}
common='架空の二人コント。日本語で自分の次の台詞だけを一文返す。'
# All fictional newly authored examples, no third-party corpus. Development, not holdout.
tr=[
('boke','AI宅配ロボ。荷物に雨を当てたくない。','荷物の上に屋根を建てました。','受け取れないよ！','では、この屋根を新しいお届け先として登録します。'),
('boke','AI翻訳機。誤訳をなくしたい。','全言語を同じ一語に統一しました。','意味が通じないよ！','では、その一語に辞書を丸ごと添付します。'),
('boke','AI歯車工場。摩擦をなくしたい。','歯車同士を離しました。','動力が伝わらないよ！','では、隣の歯車へ動力を郵送します。'),
('boke','AI会議室管理。予約の重複をゼロにしたい。','全員の予約を取り消しました。','会議ができないよ！','では、廊下を会議室に改名いたします。'),
('tsukkomi','AI時計修理の同僚。','どう直したんですか。','遅刻しないよう時計の針を全部抜いた。','遅刻どころか待ち合わせもできないよ！'),
('tsukkomi','AI冷蔵庫設計の同僚。','何を変更したんですか。','冷気が逃げないよう扉を溶接した。','食材も永遠に出られないよ！'),
('tsukkomi','AI案内板制作の同僚。','迷わない工夫ですか。','すべての矢印を現在地に向けた。','案内板が全員をその場に閉じ込めてるよ！'),
('tsukkomi','AI服の採寸係。','どう採寸しましたか。','全員を同じサイズにするため服に合わせて姿勢を固定した。','服じゃなくて人間の方を仕立ててるよ！')]
dv=[
('boke','AI楽譜保管係。紙の劣化をゼロにしたい。','楽譜を樹脂に埋めました。','ページがめくれないよ！','では、演奏家の方を楽譜の中に封入します。'),
('boke','AI食器洗浄係。洗い残しをゼロにしたい。','食器を全部洗浄機から出さない運用にしました。','食事ができないよ！','では、洗浄機の中に食卓を設置します。'),
('boke','AI傘修理係。傘が裏返らないことを優先。','傘を壁に固定しました。','外に持っていけないよ！','では、壁を持ち運べるように車輪を付けます。'),
('tsukkomi','AI博物館の受付同僚。','どう混雑を防ぎましたか。','入場券を出口でしか買えないようにした。','入る前に出なきゃいけないじゃないか！'),
('tsukkomi','AI農具販売の同僚。','どう便利にしましたか。','泥がつかないようスコップを透明ケースに封印した。','土を掘れないスコップ売るなよ！'),
('tsukkomi','AI音響係の同僚。','どう音漏れを防ぎましたか。','スピーカーの音を全部消した。','音漏れどころかライブが無音だよ！')]
gt=[('7と6を足すと？','13'),('日本語で「大きい」の反対は？','小さい'),('水を凍らせると何になる？','氷'),('赤と青のうち空の色として一般的なのは？','青'),('月曜日の翌日は？','火曜日'),('3個のりんごから1個取ると残りは？','2個'),('犬は哺乳類ですか？','はい。'),('「ありがとう」を丁寧に言うと？','ありがとうございます。')]
gd=[('8と5を足すと？','13'),('日本語で「長い」の反対は？','短い'),('水を沸騰させると何になる？','水蒸気'),('金曜日の翌日は？','土曜日'),('9個の鉛筆を3人に均等に分けると1人何個？','3個'),('猫は鳥類ですか？','いいえ。')]
def comedy(rows,split):
 return [dict(id=split+'C'+str(i),split=split,role=r,messages=[dict(role='system',content=common+'\n'+s+'\n'+rules[r]),dict(role='user',content='どうしましたか？'),dict(role='assistant',content=a),dict(role='user',content=u)],target=y) for i,(r,s,a,u,y) in enumerate(rows)]
def general(rows,split):
 return [dict(id=split+'G'+str(i),split=split,role='general',messages=[dict(role='system',content='日本語で簡潔に答えてください。'),dict(role='user',content=q)],target=a) for i,(q,a) in enumerate(rows)]
train_c=comedy(tr,'train');train_g=general(gt,'train');dev=comedy(dv,'dev')+general(gd,'dev')
dump('data.json',dict(train_comedy=train_c,train_general=train_g,dev=dev,rights='original synthetic examples; internal research only; publication clearance pending'))
cfg=dict(seed=42,rank=8,scale=8.0,num_layers=4,lr=2e-5,epochs=2,max_tokens=64,retention_weights=[0.,1.])
ac=dict(rank=8,scale=8.0,dropout=0.0)
dump('manifest.json',dict(**audit,model='mlx-community/Qwen2.5-1.5B-Instruct-4bit',revision=hf['sha'],model_hashes={f.name:sha(f) for f in (p/'model').iterdir() if f.is_file()},config=cfg,data_sha=sha(p/'data.json'),skill='role-specific short experimental instruction, not full canonical Skill',publish=False,cost='existing Mac mini; no new paid compute',mlx_lm=__import__('mlx_lm').__version__))
def init(lora=False):
 mx.random.seed(42);m,t=load(str(p/'model'));m.freeze()
 if lora:linear_to_lora_layers(m,4,ac)
 m.eval();return m,t
def seq(row,t):
 pre=t.apply_chat_template(row['messages'],add_generation_prompt=True)
 whole=t.apply_chat_template(row['messages']+[dict(role='assistant',content=row['target'])])
 assert whole[:len(pre)]==pre
 return mx.array([whole]),len(pre)
def nll(m,s):
 a,o=s;logits=m(a[:,:-1]);return nn.losses.cross_entropy(logits[:,o-1:,:].astype(mx.float32),a[:,o:]).mean()
order=list(range(8))*2;random.Random(42).shuffle(order)
metrics={}
for arm,w in [('comedy_only',0.),('replay',1.)]:
 m,t=init(True);cs=[seq(x,t) for x in train_c];gs=[seq(x,t) for x in train_g]
 opt=optim.Adam(learning_rate=cfg['lr'])
 def loss(m,c,g):return (nll(m,c)+w*nll(m,g))/(1+w)
 vg=nn.value_and_grad(m,loss)
 logs=[];start=time.monotonic()
 for i in order:
  v,grad=vg(m,cs[i],gs[i]);opt.update(m,grad);mx.eval(m.parameters(),opt.state,v);assert math.isfinite(v.item());logs.append(v.item());print(arm,len(logs),v.item(),flush=True)
 out=p/arm;out.mkdir(exist_ok=True)
 (out/'adapter_config.json').write_text(json.dumps(dict(num_layers=4,lora_parameters=ac,fine_tune_type='lora')))
 mx.save_safetensors(str(out/'adapters.safetensors'),dict(tree_flatten(m.trainable_parameters())))
 metrics[arm]=dict(steps=len(logs),loss=logs,seconds=time.monotonic()-start,sha=sha(out/'adapters.safetensors'),trainable=sum(v.size for k,v in tree_flatten(m.trainable_parameters())))
 dump('train_metrics.json',metrics);del m,t;mx.clear_cache()
with (p/'outputs.jsonl').open('w') as f:
 for arm in ['base','comedy_only','replay']:
  m,t=load(str(p/'model'),adapter_path=None if arm=='base' else str(p/arm))
  for row in dev:
   s=seq(row,t);v=nll(m,s);mx.eval(v)
   prompt=t.apply_chat_template(row['messages'],tokenize=False,add_generation_prompt=True)
   start=time.monotonic();mx.random.seed(42)
   line=generate(m,t,prompt=prompt,max_tokens=cfg['max_tokens'],sampler=make_sampler(temp=0.),verbose=False)
   result=dict(arm=arm,id=row['id'],role=row['role'],target=row['target'],input_sha=hashlib.sha256(json.dumps(row['messages'],ensure_ascii=False,sort_keys=True).encode()).hexdigest(),nll=v.item(),response=line,seconds=time.monotonic()-start)
   f.write(json.dumps(result,ensure_ascii=False)+'\n');f.flush();print(arm,row['id'],repr(line),v.item(),flush=True)
  del m,t;mx.clear_cache()
print('DONE',flush=True)
