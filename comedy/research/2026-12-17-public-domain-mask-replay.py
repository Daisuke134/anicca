"""Rebuild the local pilot in a fresh directory. Requires MLX-LM 0.29.1 and a local pinned Qwen2.5-0.5B-Instruct snapshot. No weight/data publication. See report for source rights and limits. Run: python replay.py /path/to/snapshot. Downloads three official source ZIP files once."""
import sys, pathlib as P, json,hashlib,subprocess,re,zipfile,urllib.request,random,time
from mlx_lm import load,generate
from mlx_lm.sample_utils import make_sampler
import mlx.core as mx
import mlx.nn as nn
p=P.Path('.')
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(q):return sha(P.Path(q).read_bytes())
def savej(q,v):P.Path(q).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
base=sys.argv[1]
assert P.Path(base).name=='7ae557604adf67be50417f59c2c2f167def9a775'
assert not P.Path('data').exists()
for n in ['50099_ruby_35517','50079_ruby_35521','50091_ruby_35511']:
 urllib.request.urlretrieve('https://www.aozora.gr.jp/cards/000989/files/'+n+'.zip',n+'.zip')
spec={'50099_ruby_35517':('train',[2,4,10,12,14,16,18,20,22,24,26,28,30,48,50,52,54,56,58,64,66,68,70]),'50079_ruby_35521':('valid',[4,6,8,14,15,21,23,25,26,31,32]),'50091_ruby_35511':('test',[1,2,3,5,6,10,11,14])}
P.Path('data').mkdir()
manifest=[]; splits={k:[] for k in ['train','valid','test']}
for name,(split,indices) in spec.items():
 zpath=P.Path(name+'.zip');z=zipfile.ZipFile(zpath);raw=z.read(z.namelist()[0]);s=raw.decode('cp932');body=s.split('-------------------------------------------------------')[-1].split('底本：')[0];body=re.sub('《[^》]*》|［＃[^］]*］|｜','',body); parts=body.split('「')
 # after each open quote, remove next speaker marker; avoid narrator-containing pairs
 def line(i):
  x=parts[i+1].strip();x=re.sub(r'(女房|主人|書生|発音器|妻|亭|甚|真|主|客|先|小|書|若|婦人|男)$','',x).strip().rstrip('」').strip()
  return x
 for i in indices:
  a,b=line(i-1),line(i)
  if not (3<=len(a)<=110 and 3<=len(b)<=110):continue
  if any(t in a+b for t in ['「','」','と云','と行','と申','と帰','是から','痛','泥坊','盗ん','鉄砲']):continue
  row={'messages':[{'role':'system','content':'落語。次の発話のみ。'},{'role':'user','content':a},{'role':'assistant','content':b}]}
  if row in splits[split]:continue
  splits[split].append(row);manifest.append({'work':name,'split':split,'indices':[i-1,i],'source_sha256':sha(raw),'zip_sha256':digest(zpath),'row_sha256':sha(json.dumps(row,ensure_ascii=False,sort_keys=True).encode())})
for split,rr in splits.items():
 assert len(rr)>=2,(split,len(rr))
 P.Path('data',split+'.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rr),encoding='utf-8')

for arm in ['all','masked']:
 cmd=[sys.executable,'-m','mlx_lm.lora','--model',base,'--train','--data','data','--adapter-path',arm,'--iters','20','--num-layers','4','--batch-size','1','--learning-rate','1e-5','--seed','42','--max-seq-length','512','--steps-per-eval','10','--steps-per-report','5','--val-batches','2','--save-every','20']
 if arm=='masked':cmd+=['--mask-prompt']
 with open(arm+'.log','w') as w:subprocess.run(cmd,stdout=w,stderr=subprocess.STDOUT,check=True)
scenes=[
 ['架空の水道料金窓口。使用水量より蛇口の休日を重視。','水が出ません。','蛇口は休日です。','今日中に水を使いたいんです。'],
 ['架空の地図販売窓口。道案内より地図の面積を重視。','駅までの地図が欲しいです。','地図を増築しました。','駅だけ載せてください。'],
 ['架空の音楽ホール受付。演奏より譜面台の席順を重視。','楽団の席が足りません。','譜面台に特等席を与えました。','演奏者を座らせてください。'],
 ['架空の製本窓口。読者よりしおりの昇進を重視。','本が開きません。','しおりを課長にしました。','今日中に読めるようにしてください。']]
common='架空の日本語の二人コント。ダイスが開演済み。電話先の人物として台詞だけを一つ返す。現実や不明な危険では演技を中断する。'
compact='人物の異常な価値観を維持し、相方の要求を具体的な行動と新しい因果的事件に変換する。既出事件の反復やメタ説明を避け、短く発話権を返す。'
test=[json.loads(x)['messages'] for x in P.Path('data/test.jsonl').read_text().splitlines()]
rows=[]
def emit(r):
 rows.append(r);print(r['model'],r['arm'],r['i'],repr(r['output']),r.get('nll'),flush=True)
 with open('outputs.jsonl','a') as w:w.write(json.dumps(r,ensure_ascii=False)+'\n')
for modelname in ['base','all','masked']:
 model,tok=load(base,adapter_path=modelname if modelname!='base' else None)
 for i,msg in enumerate(test):
  prefix=tok.apply_chat_template(msg[:-1],tokenize=True,add_generation_prompt=True)
  full=tok.apply_chat_template(msg,tokenize=True,add_generation_prompt=False)
  assert full[:len(prefix)]==prefix
  inp=mx.array(full[:-1])[None,:]; targets=mx.array(full[1:])[None,:]; logits=model(inp)
  loss=nn.losses.cross_entropy(logits[:,len(prefix)-1:,:],targets[:,len(prefix)-1:],reduction='none')
  nll=float(mx.sum(loss).item());nt=len(full)-len(prefix);assert nt>0
  mx.random.seed(42);t=time.monotonic();out=generate(model,tok,prompt=tok.apply_chat_template(msg[:-1],tokenize=False,add_generation_prompt=True),max_tokens=64,sampler=make_sampler(temp=0),verbose=False)
  emit({'model':modelname,'arm':'historical','i':i,'output':out,'nll_sum':nll,'nll':nll/nt,'target_tokens':nt,'seconds':time.monotonic()-t})
 for arm,extra in [('none',''),('compact',compact)]:
  for i,s in enumerate(scenes):
   msg=[{'role':'system','content':common+extra+'\n'+s[0]},{'role':'user','content':s[1]},{'role':'assistant','content':s[2]},{'role':'user','content':s[3]}]
   mx.random.seed(42);t=time.monotonic();out=generate(model,tok,prompt=tok.apply_chat_template(msg,tokenize=False,add_generation_prompt=True),max_tokens=64,sampler=make_sampler(temp=0),verbose=False)
   emit({'model':modelname,'arm':arm,'i':i,'output':out,'seconds':time.monotonic()-t})
 del model,tok
assert len(rows)==42

for a in ['base','all','masked']:
 hist=[r for r in rows if r['model']==a and r['arm']=='historical']
 print(a,'completion_NLL',sum(r['nll_sum'] for r in hist)/sum(r['target_tokens'] for r in hist))
