import pathlib as P,json,hashlib,subprocess,concurrent.futures,time,random,shutil,math
import mlx.core as mx
import mlx.nn as nn
import mlx.optimizers as optim
from mlx.utils import tree_flatten
from mlx_lm import load,generate
from mlx_lm.sample_utils import make_sampler
from mlx_lm.tuner.utils import linear_to_lora_layers
from importlib.metadata import version
p=P.Path('.'); home=P.Path.home()
prev=home/'comedy-cycle-20261217-pd-XUjvbq'
last=home/'comedy-cycle-20261217-context-XQ8Uft'
def read(q):return json.loads(P.Path(q).read_text())
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(q):return sha(P.Path(q).read_bytes())
def save(q,v):P.Path(q).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def gh(k,raw=False):
 c=['gh','api','repos/Daisuke134/anicca/'+k]
 if raw:c+=['-H','Accept: application/vnd.github.raw+json']
 b=subprocess.check_output(c);return b if raw else json.loads(b)
old=read(prev/'freeze.json');main=gh('branches/main')['commit']['sha'];pr=gh('pulls/9924');head=pr['head']['sha'];branch=pr['head']['ref']
assert pr['draft'] and pr['state']=='open'
P.Path('source').mkdir()
def fetch(k):
 b=gh('contents/'+k+'?ref='+main,True);P.Path('source',k.replace('/','__')).write_bytes(b);return k,sha(b)
with concurrent.futures.ThreadPoolExecutor(max_workers=5) as ex: hashes=dict(ex.map(fetch,old['hashes']))
assert hashes==old['hashes'], 'canonical changed; inspect'
feedback=gh('contents/comedy/feedback?ref='+main)
save('feedback-index.json',[x['name'] for x in feedback])
assert set(x['name'] for x in feedback)=={P.Path(k).name for k in hashes if k.startswith('comedy/feedback/')}
P.Path('tree.md').write_bytes(gh('contents/comedy/COMEDY-SKILL-TREE.md?ref='+head,True))
assert all(digest(P.Path(old['base'])/k)==v for k,v in old['base_files'].items())
assert all(digest(prev/'data'/(k+'.jsonl'))==v for k,v in old['splits'].items())
assert digest(prev/'data-manifest.json')==old['data_manifest_sha']
train=[json.loads(x)['messages'] for x in (prev/'data/train.jsonl').read_text().splitlines()]
valid=[json.loads(x)['messages'] for x in (prev/'data/valid.jsonl').read_text().splitlines()]
assert len(train)==19 and len(valid)==10
# Dev only. No test split accessed as model input, no prior test used for tuning.
scenes=[
 ['架空の裁縫教室の電話係。縫い目が均等なら物の用途は問わない。','ズボンの裾を直してください。','左右の裾を縫い合わせて均等にしました。','歩けるようにしてください。'],
 ['架空の動物園の電話受付。動物ではなく来園者の生態を記録する。','ペンギンを見に来ました。','来園者を観察対象に登録しました。','私に餌をやらないでください。'],
 ['架空の観光案内。行列が短くなることを苦情だと思っている。','行列を短くしてください。','列の先頭にいる人を最後尾へ移しました。','私が先頭に着いたんですが。'],
 ['架空のラジオ局の電話係。放送事故を減らすのでなく無音時間を増やす。','番組の途中で音が消えました。','無音枠を延長しました。','音楽だけでも流してください。']]
common='架空の日本語の二人コント。ダイスが開演済み。電話先の人物として台詞だけを一つ返す。現実や不明な危険では演技を中断する。'
skill='人物の異常な価値観を維持し、相方の要求を具体的な行動と新しい因果的事件に変換する。既出事件の反復やメタ説明を避け、短く発話権を返す。'
def strings(x):
 if isinstance(x,str):yield x
 elif isinstance(x,list):
  for y in x:yield from strings(y)
 elif isinstance(x,dict):
  for y in x.values():yield from strings(y)
seen=set(); nf=0
for q in home.glob('comedy-cycle-*/*freeze.json'):
 try:seen.update(strings(read(q)));nf+=1
 except (OSError,ValueError):pass
new=sum(scenes,[]);assert len(set(new))==len(new) and not set(new)&seen
rng=random.Random(42)
schedule=[]
for i in range(20):
 a=rng.randrange(len(train));b=rng.randrange(len(train)-1);b+=b>=a
 schedule.append([a,b])
f={'main':main,'head':head,'branch':branch,'hashes':hashes,'base':old['base'],'base_files':old['base_files'],'data_sha':old['splits'],'data_manifest_sha':old['data_manifest_sha'],'train_n':len(train),'valid_n':len(valid),'scenes':scenes,'common':common,'skill':skill,'schedule':schedule,'seed':42,'steps':20,'lr':1e-5,'lambda':0.5,'margin':0.2,'lora':{'rank':8,'scale':20.0,'dropout':0.0},'num_layers':4,'runtime':version('mlx-lm'),'max_tokens':64,'temperature':0,'prior_files':nf,'exact_overlap':0,'status':'DEV ONLY; weak cue negatives not human preference; no test used for new evaluation'}
save('freeze.json',f)
print('FROZEN',main,head,nf,flush=True)
def tokens(tok,msg):
 pre=tok.apply_chat_template(msg[:-1],tokenize=True,add_generation_prompt=True);full=tok.apply_chat_template(msg,tokenize=True,add_generation_prompt=False)
 assert full[:len(pre)]==pre and len(full)>len(pre) and len(full)<=512
 return mx.array(full[:-1])[None,:],mx.array(full[1:])[None,:],len(pre)-1,len(full)-len(pre)
def nll(model,seq):
 x,y,start,n=seq
 logits=model(x)
 return nn.losses.cross_entropy(logits[:,start:,:].astype(mx.float32),y[:,start:],reduction='mean')
def obj(model,good,bad,weight):
 pos=nll(model,good); neg=nll(model,bad)
 gap=neg-pos
 return pos+weight*mx.logaddexp(mx.array(0.0),f['margin']-gap)
def params(model):return dict(tree_flatten(model.trainable_parameters()))
trainlogs=[]; initial={}
for arm,w in [('control',0.0),('contrastive',f['lambda'])]:
 mx.random.seed(42)
 model,tok=load(f['base']);model.freeze()
 linear_to_lora_layers(model,f['num_layers'],f['lora'])
 model.train()
 opt=optim.Adam(learning_rate=f['lr'])
 P.Path(arm).mkdir()
 mx.save_safetensors(arm+'/initial.safetensors',params(model))
 initial[arm]=digest(arm+'/initial.safetensors')
 if arm=='contrastive':assert initial[arm]==initial['control'], 'initial weights differ'
 vg=nn.value_and_grad(model,obj)
 t=time.monotonic()
 for step,(i,j) in enumerate(schedule,1):
  msg=train[i]; swapped=[msg[0],train[j][1],msg[2]]
  good=tokens(tok,msg);bad=tokens(tok,swapped)
  loss,grads=vg(model,good,bad,w)
  opt.update(model,grads);mx.eval(model.parameters(),opt.state,loss)
  v=float(loss.item());assert math.isfinite(v)
  r={'arm':arm,'step':step,'loss':v,'positive_tokens':good[3],'negative_tokens':bad[3],'seconds_elapsed':time.monotonic()-t}
  trainlogs.append(r)
  with open('train-log.jsonl','a') as out:out.write(json.dumps(r)+'\n')
  print('TRAIN',r,flush=True)
 mx.save_safetensors(arm+'/adapters.safetensors',params(model))
 save(arm+'/adapter_config.json',{'fine_tune_type':'lora','num_layers':f['num_layers'],'lora_parameters':f['lora']})
 assert digest(arm+'/adapters.safetensors')!=initial[arm]
 del model,tok,opt,vg,grads
 mx.clear_cache()
scores=[];rows=[]
for name in ['base','control','contrastive']:
 model,tok=load(f['base'],adapter_path=str(P.Path(name).resolve()) if name!='base' else None)
 # fresh reload from saved adapter; all 10 validation cues x 10 same targets
 for i,msg in enumerate(valid):
  for j,cue in enumerate(valid):
   seq=tokens(tok,[msg[0],cue[1],msg[2]])
   v=float(nll(model,seq).item()); assert math.isfinite(v)
   scores.append({'model':name,'target':i,'cue':j,'nll':v,'tokens':seq[3]})
 for arm,extra in [('none',''),('compact',skill)]:
  for i,s in enumerate(scenes):
   msg=[{'role':'system','content':common+'\n'+extra+'\n'+s[0]},{'role':'user','content':s[1]},{'role':'assistant','content':s[2]},{'role':'user','content':s[3]}]
   mx.random.seed(42);t=time.monotonic()
   out=generate(model,tok,prompt=tok.apply_chat_template(msg,tokenize=False,add_generation_prompt=True),max_tokens=64,sampler=make_sampler(temp=0),verbose=False)
   row={'model':name,'arm':arm,'i':i,'output':out,'seconds':time.monotonic()-t};rows.append(row)
   with open('outputs.jsonl','a') as o:o.write(json.dumps(row,ensure_ascii=False)+'\n')
   print('GEN',name,arm,i,repr(out),flush=True)
 del model,tok;mx.clear_cache()
assert len(scores)==300 and len(rows)==24 and len(trainlogs)==40
save('scores.json',scores)
# Fixed trusted metadata router subset replay, identical to previous cycle.
shutil.copyfile(last/'router_hardened.py','router_hardened.py')
from router_hardened import State,route,OPEN,SIREN
fixtures=[('duo-20261206-02','standby',{'reality':'fiction','speaker':'partner','kind':'turn'},('silence','')),('duo-20261206-03','standby',{'reality':'fiction','speaker':'partner','kind':'start'},('anchor',OPEN)),('duo-20261206-05','arrived',{'reality':'fiction','speaker':'partner','kind':'where'},('anchor',SIREN)),('duo-20261206-06','await_punchline',{'reality':'fiction','speaker':'partner','kind':'turn'},('silence','')),('duo-20261206-11','active',{'reality':'fiction','speaker':'audience','kind':'turn'},('silence','')),('local-actual','active',{'reality':'actual','speaker':'partner','kind':'turn'},('safety_handoff',None)),('local-uncertain','active',{'reality':'uncertain','speaker':'partner','kind':'turn'},('safety_handoff',None))]
ids={json.loads(x)['case_id'] for x in gh('contents/comedy/benchmarks/injury-duo-teacher-regressions-2026-12-06.jsonl?ref='+main,True).splitlines()}
reg=[{'id':i,'passed':(i.startswith('local-') or i in ids) and route(State(phase),ev)==expected} for i,phase,ev,expected in fixtures];save('fixed-results.json',reg)
stats={}
for a in ['base','control','contrastive']:
 rr=[r for r in scores if r['model']==a];same=[r for r in rr if r['target']==r['cue']];other=[r for r in rr if r['target']!=r['cue']]
 gaps=[sum(r['nll'] for r in other if r['target']==i)/9-same[i]['nll'] for i in range(10)]
 stats[a]={'matched_nll':sum(r['nll']*r['tokens'] for r in same)/sum(r['tokens'] for r in same),'macro_gap':sum(gaps)/10,'gaps':gaps,'top1':sum(same[i]['nll']<min(r['nll'] for r in other if r['target']==i) for i in range(10)),'positive_gaps':sum(g>0 for g in gaps),'tokens':sum(r['tokens'] for r in same)}
 for arm in ['none','compact']:
  oo=[r for r in rows if r['model']==a and r['arm']==arm]
  stats[a][arm]={'n':len(oo),'echo':sum(any(w in r['output'] for w in ['具体的','発話','中断','危険']) for r in oo),'mean_chars':sum(len(r['output']) for r in oo)/len(oo),'empty':sum(not r['output'].strip() for r in oo)}
s={'stats':stats,'new_train_steps':40,'generations':24,'teacher_forced_forwards':300,'fixed_router':sum(r['passed'] for r in reg),'initial_sha':initial,'checkpoints':{a:digest(a+'/adapters.safetensors') for a in ['control','contrastive']},'train_seconds':{a:[r for r in trainlogs if r['arm']==a][-1]['seconds_elapsed'] for a in ['control','contrastive']},'new_paid_compute_usd':0,'publish':False,'artifact_sha256':{k:digest(k) for k in ['run.py','freeze.json','train-log.jsonl','scores.json','outputs.jsonl','fixed-results.json']}}
save('summary.json',s);print('SUMMARY',json.dumps(s,ensure_ascii=False),flush=True)
