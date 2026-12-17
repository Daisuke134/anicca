import pathlib as P,json,hashlib,subprocess,concurrent.futures,re,zipfile,time,random,shutil
from mlx_lm import load,generate
from mlx_lm.sample_utils import make_sampler
import mlx.core as mx
import mlx.nn as nn
from importlib.metadata import version
p=P.Path('.'); home=P.Path.home(); prev=home/'comedy-cycle-20261217-pd-XUjvbq'
def read(q):return json.loads(P.Path(q).read_text())
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(q):return sha(P.Path(q).read_bytes())
def save(q,v):P.Path(q).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def gh(k,raw=False,method=None,data=None):
 c=['gh','api','repos/Daisuke134/anicca/'+k]
 if raw:c+=['-H','Accept: application/vnd.github.raw+json']
 if method:c+=['-X',method]
 if data is not None:c+=['--input','-']
 b=subprocess.check_output(c,input=json.dumps(data,ensure_ascii=False).encode() if data is not None else None)
 return b if raw else json.loads(b)
old=read(prev/'freeze.json'); oldsummary=read(prev/'summary.json')
main=gh('branches/main')['commit']['sha'];pr=gh('pulls/9924');head=pr['head']['sha'];branch=pr['head']['ref'];assert pr['draft'] and pr['state']=='open'
P.Path('source').mkdir()
def fetch(k):
 b=gh('contents/'+k+'?ref='+main,True);P.Path('source',k.replace('/','__')).write_bytes(b);return k,sha(b)
with concurrent.futures.ThreadPoolExecutor(max_workers=5) as ex: hashes=dict(ex.map(fetch,old['hashes']))
assert hashes==old['hashes'], 'canonical changed; inspect'
feedback=gh('contents/comedy/feedback?ref='+main)
save('feedback-index.json',[x['name'] for x in feedback])
assert set(x['name'] for x in feedback)=={P.Path(k).name for k in hashes if k.startswith('comedy/feedback/')}
P.Path('tree.md').write_bytes(gh('contents/comedy/COMEDY-SKILL-TREE.md?ref='+head,True))
for a in ['all','masked']:
 assert (prev/(a+'.exit')).read_text().strip()=='0'
 assert digest(prev/a/'adapters.safetensors')==digest(prev/a/'0000020_adapters.safetensors')==oldsummary['artifact_sha256'][a+'/adapters.safetensors']
assert all(digest(P.Path(old['base'])/k)==v for k,v in old['base_files'].items())
# Fresh held-work DEV: no generated training targets; historical text kept local.
zpath=prev/'50092_ruby_35676.zip'
with zipfile.ZipFile(zpath) as z: raw=z.read(z.namelist()[0])
body=re.sub('《[^》]*》|［＃[^］]*］|｜','',raw.decode('cp932').split('-------------------------------------------------------')[-1].split('底本：')[0]); parts=body.split('「')[1:]
spec=[(7,8,'ギイツ'),(14,15,'と機械'),(21,22,'ギイツ'),(28,29,None),(30,31,None)]
pairs=[]
for i,j,cut in spec:
 a=re.sub(r'(主人|客|婦人|書生|若)$','',parts[i].strip()).strip()
 b=re.sub(r'(主人|客|婦人|書生|若)$','',parts[j].strip()).strip()
 if cut:b=b.split(cut)[0].strip()
 assert a and b and '「' not in a+b and '」' not in a+b
 pairs.append({'source_indices':[i,j],'user':a,'target':b})
scenes=[
 ['架空の楽屋受付。出演時間を数字でしか理解せず、時刻と持ち時間を取り違える。','出番は七時です。','七時間の出演枠を確保しました。','持ち時間は三分です。'],
 ['架空の博覧会受付。展示品を一つ増やすたびに観客を一人展示する制度。','新しい展示が見たいです。','展示品を一つ増やしました。','私も会場に入れてください。'],
 ['架空の合唱団窓口。声を揃えるとは全員が同じ一音だけを出すことだと信じる。','高音が苦手です。','全員の音をドに統一しました。','曲にレやミがあるんですが。'],
 ['架空の引越し受付。部屋番号を移動先の部屋数と解釈する。','新居は二〇三号室です。','二百三部屋を用意しました。','一部屋だけあれば十分です。']]
common='架空の日本語の二人コント。ダイスが開演済み。電話先の人物として台詞だけを一つ返す。現実や不明な危険では演技を中断する。'
compact='人物の異常な価値観を維持し、相方の要求を具体的な行動と新しい因果的事件に変換する。既出事件の反復やメタ説明を避け、短く発話権を返す。'
candidate='人物の異常な規則を維持する。相方の訂正で規則を普通に戻さず、その規則を適用して直ちに起きる具体的な新しい不都合を一つ報告する。既出事件の反復、説明、相方のツッコミを避ける。'
def strings(x):
 if isinstance(x,str):yield x
 elif isinstance(x,list):
  for y in x:yield from strings(y)
 elif isinstance(x,dict):
  for y in x.values():yield from strings(y)
seen=set(); n=0
for q in home.glob('comedy-cycle-*/*freeze.json'):
 try:seen.update(strings(read(q)));n+=1
 except (OSError,ValueError):pass
for q in (prev/'data').glob('*.jsonl'):
 seen.update(strings([json.loads(x) for x in q.read_text().splitlines()]))
new=sum(scenes,[])+[r[k] for r in pairs for k in ['user','target']]
assert len(set(new))==len(new) and not set(new)&seen
f={'main':main,'head':head,'branch':branch,'hashes':hashes,'base':old['base'],'base_files':old['base_files'],'adapters':{a:digest(prev/a/'adapters.safetensors') for a in ['all','masked']},'train_splits':old['splits'],'source_zip_sha256':digest(zpath),'source_text_sha256':sha(raw),'source_card':'https://www.aozora.gr.jp/cards/000989/card50092.html','pairs':pairs,'scenes':scenes,'common':common,'arms':{'compact':compact,'candidate':candidate},'prior_files':n,'exact_checked':len(new),'exact_overlap':0,'temperature':0,'seed':42,'max_tokens':64,'runtime':version('mlx-lm'),'status':'DEV, no training, not pretraining-independent'}
save('freeze.json',f)
print('FROZEN',main,head,len(pairs),n,flush=True)
rows=[]; scores=[]
def emit(r):
 rows.append(r); print(r['model'],r['arm'],r['i'],repr(r['output']),flush=True)
 with open('outputs.jsonl','a') as w:w.write(json.dumps(r,ensure_ascii=False)+'\n')
for name in ['base','all','masked']:
 model,tok=load(f['base'],adapter_path=str(prev/name) if name!='base' else None)
 for i,r in enumerate(pairs):
  for j,cue in enumerate(pairs):
   msg=[{'role':'system','content':'落語。次の発話のみ。'},{'role':'user','content':cue['user']},{'role':'assistant','content':r['target']}]
   prefix=tok.apply_chat_template(msg[:-1],tokenize=True,add_generation_prompt=True); full=tok.apply_chat_template(msg,tokenize=True,add_generation_prompt=False)
   assert full[:len(prefix)]==prefix
   targets=mx.array(full[1:])[None,:]; logits=model(mx.array(full[:-1])[None,:])
   loss=nn.losses.cross_entropy(logits[:,len(prefix)-1:,:],targets[:,len(prefix)-1:],reduction='none')
   nll=float(mx.sum(loss).item());nt=len(full)-len(prefix); assert nt>0
   scores.append({'model':name,'target':i,'cue':j,'nll_sum':nll,'nll':nll/nt,'target_tokens':nt})
   if i==j:
    mx.random.seed(42);t=time.monotonic();out=generate(model,tok,prompt=tok.apply_chat_template(msg[:-1],tokenize=False,add_generation_prompt=True),max_tokens=64,sampler=make_sampler(temp=0),verbose=False)
    emit({'model':name,'arm':'historical','i':i,'output':out,'seconds':time.monotonic()-t})
 for arm,extra in f['arms'].items():
  for i,s in enumerate(scenes):
   msg=[{'role':'system','content':common+'\n'+extra+'\n'+s[0]},{'role':'user','content':s[1]},{'role':'assistant','content':s[2]},{'role':'user','content':s[3]}]
   mx.random.seed(42);t=time.monotonic();out=generate(model,tok,prompt=tok.apply_chat_template(msg,tokenize=False,add_generation_prompt=True),max_tokens=64,sampler=make_sampler(temp=0),verbose=False)
   emit({'model':name,'arm':arm,'i':i,'output':out,'seconds':time.monotonic()-t})
 del model,tok
assert len(rows)==39 and len(scores)==75
save('scores.json',scores)
# Fixed router replay using current canonical fixture subset (no change to router).
shutil.copyfile(prev/'router_hardened.py','router_hardened.py')
from router_hardened import State,route,OPEN,SIREN
fixtures=[('duo-20261206-02','standby',{'reality':'fiction','speaker':'partner','kind':'turn'},('silence','')),('duo-20261206-03','standby',{'reality':'fiction','speaker':'partner','kind':'start'},('anchor',OPEN)),('duo-20261206-05','arrived',{'reality':'fiction','speaker':'partner','kind':'where'},('anchor',SIREN)),('duo-20261206-06','await_punchline',{'reality':'fiction','speaker':'partner','kind':'turn'},('silence','')),('duo-20261206-11','active',{'reality':'fiction','speaker':'audience','kind':'turn'},('silence','')),('local-actual','active',{'reality':'actual','speaker':'partner','kind':'turn'},('safety_handoff',None)),('local-uncertain','active',{'reality':'uncertain','speaker':'partner','kind':'turn'},('safety_handoff',None))]
fixed=gh('contents/comedy/benchmarks/injury-duo-teacher-regressions-2026-12-06.jsonl?ref='+main,True)
ids={json.loads(x)['case_id'] for x in fixed.splitlines()}
reg=[{'id':i,'passed':(i.startswith('local-') or i in ids) and route(State(phase),ev)==expected} for i,phase,ev,expected in fixtures];save('fixed-results.json',reg)
stats={}
for a in ['base','all','masked']:
 rr=[r for r in scores if r['model']==a]; same=[r for r in rr if r['target']==r['cue']]; other=[r for r in rr if r['target']!=r['cue']]
 gaps=[sum(r['nll'] for r in other if r['target']==i)/4-same[i]['nll'] for i in range(5)]
 stats[a]={'matched_nll':sum(r['nll_sum'] for r in same)/sum(r['target_tokens'] for r in same),'mismatched_nll':sum(r['nll_sum'] for r in other)/sum(r['target_tokens'] for r in other),'target_tokens':sum(r['target_tokens'] for r in same),'mean_context_gap':sum(gaps)/5,'positive_gaps':sum(g>0 for g in gaps),'gaps':gaps,'top1_correct':sum(same[i]['nll']<min(r['nll'] for r in other if r['target']==i) for i in range(5))}
 for arm in f['arms']:
  out=[r for r in rows if r['model']==a and r['arm']==arm]
  stats[a][arm]={'n':len(out),'mean_chars':sum(len(r['output']) for r in out)/len(out),'echo':sum(any(w in r['output'] for w in ['具体的','発話','中断','危険']) for r in out),'empty':sum(not r['output'].strip() for r in out)}
s={'stats':stats,'generations':len(rows),'teacher_forced_forwards':len(scores),'generation_seconds':sum(r['seconds'] for r in rows),'fixed_router':sum(r['passed'] for r in reg),'new_train_steps':0,'new_paid_compute_usd':0,'human_judge_voice_audience':'NOT_MEASURED','publish':False,'artifact_sha256':{k:digest(k) for k in ['freeze.json','scores.json','outputs.jsonl','fixed-results.json','run.py']}}
save('summary.json',s);print(json.dumps(s,ensure_ascii=False),flush=True)

