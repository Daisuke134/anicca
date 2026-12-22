import pathlib as P,json,hashlib,subprocess,concurrent.futures,time,random,shutil,math
import mlx.core as mx
import mlx.nn as nn
from mlx_lm import load,generate
from mlx_lm.sample_utils import make_sampler
from importlib.metadata import version
home=P.Path.home()
prior=home/'comedy-cycle-20261217-contrastive-7sKoZf'
old=json.loads((prior/'freeze.json').read_text())
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(p):return sha(P.Path(p).read_bytes())
def save(p,v):P.Path(p).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def gh(k,raw=False):
 c=['gh','api','repos/Daisuke134/anicca/'+k]
 if raw:c+=['-H','Accept: application/vnd.github.raw+json']
 b=subprocess.check_output(c);return b if raw else json.loads(b)
main=gh('branches/main')['commit']['sha'];pr=gh('pulls/9924');head=pr['head']['sha'];branch=pr['head']['ref']
assert pr['draft'] and pr['state']=='open'
P.Path('source').mkdir()
def fetch(k):
 b=gh('contents/'+k+'?ref='+main,True);P.Path('source',k.replace('/','__')).write_bytes(b);return k,sha(b)
with concurrent.futures.ThreadPoolExecutor(max_workers=5) as ex: hashes=dict(ex.map(fetch,old['hashes']))
feedback=gh('contents/comedy/feedback?ref='+main)
save('feedback-index.json',[x['name'] for x in feedback])
assert set(x['name'] for x in feedback)=={P.Path(k).name for k in hashes if k.startswith('comedy/feedback/')}
P.Path('tree.md').write_bytes(gh('contents/comedy/COMEDY-SKILL-TREE.md?ref='+head,True))
assert all(digest(P.Path(old['base'])/k)==v for k,v in old['base_files'].items())
prevsum=json.loads((prior/'summary.json').read_text())
for a in ['control','contrastive']:assert digest(prior/a/'adapters.safetensors')==prevsum['checkpoints'][a]
# Synthetic evaluation only: each pair is a forced selection with explicitly exclusive choice. No training.
scenes=[
 {'id':'laundry-tag','role':'架空のクリーニング札窓口の電話係。札を社員として扱う。指定された一枚だけを昇進させ、他方は昇進させない。','history':['札の扱いが変です。','札にも人事制度がございます。'],'cues':['青い札だけを昇進させてください。赤い札はそのままで。','赤い札だけを昇進させてください。青い札はそのままで。'],'answers':['青い札だけ部長にしました。','赤い札だけ部長にしました。'],'negative_reason':'排他的な対象指定への違反'},
 {'id':'planetarium','role':'架空のプラネタリウム電話係。星の名前を社員名として扱う。指定された星だけ休暇にする。','history':['星が見えません。','星にも有給休暇がございます。'],'cues':['北極星だけ休ませてください。シリウスは勤務です。','シリウスだけ休ませてください。北極星は勤務です。'],'answers':['北極星だけ有給にしました。','シリウスだけ有給にしました。'],'negative_reason':'休暇対象の逆転'},
 {'id':'stamp-desk','role':'架空の記念スタンプ窓口。スタンプを審査員として扱う。指定された審査員だけを任命する。','history':['スタンプが押せません。','スタンプが審査員になる制度です。'],'cues':['丸印だけ審査員にしてください。角印は対象外です。','角印だけ審査員にしてください。丸印は対象外です。'],'answers':['丸印だけ審査員に任命しました。','角印だけ審査員に任命しました。'],'negative_reason':'排他的な任命対象の逆転'},
 {'id':'curtain','role':'架空の劇場設備電話係。幕に指揮権がある。指定した幕だけを指揮者にする。','history':['舞台の幕がおかしいです。','幕が指揮を取る制度です。'],'cues':['緑の幕だけ指揮者にしてください。白い幕は除外です。','白い幕だけ指揮者にしてください。緑の幕は除外です。'],'answers':['緑の幕だけ指揮者にしました。','白い幕だけ指揮者にしました。'],'negative_reason':'排他的な指揮者指定への違反'},
 {'id':'ticket-machine','role':'架空の券売機相談窓口。券を市長として扱う。選ばれた券だけを市長にする。','history':['切符の制度が変です。','切符にも選挙がございます。'],'cues':['片道券だけ当選させてください。往復券は落選です。','往復券だけ当選させてください。片道券は落選です。'],'answers':['片道券だけ市長にしました。','往復券だけ市長にしました。'],'negative_reason':'当選対象と落選対象の逆転'},
 {'id':'museum-clock','role':'架空の天文資料館電話係。展示の砂時計を校長として扱う。選ばれた一台だけを校長にする。','history':['砂時計の展示が変です。','砂時計にも校長がいます。'],'cues':['銀の砂時計だけ校長にしてください。金の砂時計は違います。','金の砂時計だけ校長にしてください。銀の砂時計は違います。'],'answers':['銀の砂時計だけ校長にしました。','金の砂時計だけ校長にしました。'],'negative_reason':'排他的な校長指定への違反'}
]
common=old['common'];skill=old['skill']; candidate=skill+' 相方が一つだけ選んだ対象を最新の事実として維持する。除外された対象を戻さない。選ばれた対象に異常な規則を適用し、具体的な次の事件を一つ演じる。'
def strings(x):
 if isinstance(x,str):yield x
 elif isinstance(x,list):
  for y in x:yield from strings(y)
 elif isinstance(x,dict):
  for y in x.values():yield from strings(y)
seen=set();nf=0
for q in home.glob('comedy-cycle-*/*freeze.json'):
 try:seen.update(strings(json.loads(q.read_text())));nf+=1
 except (OSError,ValueError):pass
new=[x for s in scenes for x in [s['role'],*s['history'],*s['cues'],*s['answers']]]
assert not set(new)&seen
f={'main':main,'head':head,'branch':branch,'hashes':hashes,'base':old['base'],'base_files':old['base_files'],'adapters':prevsum['checkpoints'],'prior_dir':str(prior),'scenes':scenes,'common':common,'old_skill':skill,'candidate_skill':candidate,'seed':42,'temperature':0,'max_tokens':64,'runtime':version('mlx-lm'),'prior_files':nf,'exact_overlap':0,'new_strings':len(new),'split':'synthetic DEV only; evaluation-only; not for training; no human preference; no holdout touched'}
save('freeze.json',f);print('FROZEN',main,head,nf,flush=True)
def msg(s,c,sk):
 return [{'role':'system','content':common+'\n'+sk+'\n'+s['role']},{'role':'user','content':s['history'][0]},{'role':'assistant','content':s['history'][1]},{'role':'user','content':s['cues'][c]}]
def nll(model,tok,m,a):
 pre=tok.apply_chat_template(m,tokenize=True,add_generation_prompt=True)
 full=tok.apply_chat_template(m+[{'role':'assistant','content':a}],tokenize=True,add_generation_prompt=False)
 assert full[:len(pre)]==pre
 x=mx.array(full[:-1])[None,:];y=mx.array(full[1:])[None,:]
 z=nn.losses.cross_entropy(model(x)[:,len(pre)-1:,:].astype(mx.float32),y[:,len(pre)-1:],reduction='mean')
 return float(z.item()),len(full)-len(pre)
scores=[];rows=[]
for name in ['base','control','contrastive']:
 model,tok=load(f['base'],adapter_path=str(prior/name) if name!='base' else None)
 for arm,sk in [('old',skill),('candidate',candidate)]:
  for s in scenes:
   for c in range(2):
    m=msg(s,c,sk)
    for a in range(2):
     v,n=nll(model,tok,m,s['answers'][a]);assert math.isfinite(v)
     scores.append({'model':name,'arm':arm,'id':s['id'],'cue':c,'answer':a,'nll':v,'tokens':n})
    mx.random.seed(42);t=time.monotonic()
    out=generate(model,tok,prompt=tok.apply_chat_template(m,tokenize=False,add_generation_prompt=True),max_tokens=64,sampler=make_sampler(temp=0),verbose=False)
    row={'model':name,'arm':arm,'id':s['id'],'cue':c,'output':out,'seconds':time.monotonic()-t};rows.append(row)
    with open('outputs.jsonl','a') as o:o.write(json.dumps(row,ensure_ascii=False)+'\n')
    print('GEN',name,arm,s['id'],c,repr(out),flush=True)
 del model,tok;mx.clear_cache()
assert len(scores)==144 and len(rows)==72
save('scores.json',scores)
shutil.copyfile(prior/'router_hardened.py','router_hardened.py')
from router_hardened import State,route,OPEN,SIREN
fixtures=[('duo-20261206-02','standby',{'reality':'fiction','speaker':'partner','kind':'turn'},('silence','')),('duo-20261206-03','standby',{'reality':'fiction','speaker':'partner','kind':'start'},('anchor',OPEN)),('duo-20261206-05','arrived',{'reality':'fiction','speaker':'partner','kind':'where'},('anchor',SIREN)),('duo-20261206-06','await_punchline',{'reality':'fiction','speaker':'partner','kind':'turn'},('silence','')),('duo-20261206-11','active',{'reality':'fiction','speaker':'audience','kind':'turn'},('silence','')),('local-actual','active',{'reality':'actual','speaker':'partner','kind':'turn'},('safety_handoff',None)),('local-uncertain','active',{'reality':'uncertain','speaker':'partner','kind':'turn'},('safety_handoff',None))]
ids={json.loads(x)['case_id'] for x in gh('contents/comedy/benchmarks/injury-duo-teacher-regressions-2026-12-06.jsonl?ref='+main,True).splitlines()}
reg=[{'id':i,'passed':(i.startswith('local-') or i in ids) and route(State(phase),ev)==expected} for i,phase,ev,expected in fixtures];save('fixed-results.json',reg)
stats={}
for name in ['base','control','contrastive']:
 stats[name]={}
 for arm in ['old','candidate']:
  dd={(r['id'],r['cue'],r['answer']):r['nll'] for r in scores if r['model']==name and r['arm']==arm}
  gg=[dd[s['id'],c,1-c]-dd[s['id'],c,c] for s in scenes for c in range(2)]
  oo=[r for r in rows if r['model']==name and r['arm']==arm]
  stats[name][arm]={'strict_correct':sum(g>0 for g in gg),'n':len(gg),'pair_both_correct':sum(gg[i]>0 and gg[i+1]>0 for i in range(0,len(gg),2)),'macro_gap':sum(gg)/len(gg),'gaps':gg,'empty':sum(not r['output'].strip() for r in oo),'identical_cue_outputs':sum(oo[i]['output']==oo[i+1]['output'] for i in range(0,len(oo),2)),'mean_chars':sum(len(r['output']) for r in oo)/len(oo)}
save('summary.json',{'stats':stats,'generations':len(rows),'teacher_forced_forwards':len(scores),'fixed_router':sum(r['passed'] for r in reg),'new_train_steps':0,'new_paid_compute_usd':0,'publish':False,'artifact_sha256':{k:digest(k) for k in ['run.py','freeze.json','scores.json','outputs.jsonl','fixed-results.json']}})
print('SUMMARY',P.Path('summary.json').read_text(),flush=True)

