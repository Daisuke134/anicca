import pathlib as P,json,hashlib,subprocess,concurrent.futures,time,random,shutil,urllib.request,os
p=P.Path('.');home=P.Path.home();prior=home/'comedy-cycle-20261218-pairwise-OQPZnq'
def save(k,v):p.joinpath(k).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def sha(b):return hashlib.sha256(b).hexdigest()
def gh(k,raw=False):
 c=['gh','api','repos/Daisuke134/anicca/'+k]
 if raw:c+=['-H','Accept: application/vnd.github.raw+json']
 b=subprocess.check_output(c);return b if raw else json.loads(b)
def api(k,data=None):
 req=urllib.request.Request('http://127.0.0.1:11439/api/'+k,data=json.dumps(data).encode() if data is not None else None,headers={'Content-Type':'application/json'})
 return json.loads(urllib.request.urlopen(req,timeout=90).read())
old=json.loads((prior/'freeze.json').read_text());main=gh('branches/main')['commit']['sha'];pr=gh('pulls/9924');head=pr['head']['sha'];branch=pr['head']['ref']
assert pr['draft'] and pr['state']=='open'
p.joinpath('source').mkdir()
feedback=gh('contents/comedy/feedback?ref='+main)
paths=set(old['hashes'])|{'comedy/feedback/'+x['name'] for x in feedback if x['type']=='file'}
def fetch(k):
 b=gh('contents/'+k+'?ref='+main,True);p.joinpath('source',k.replace('/','__')).write_bytes(b);return k,sha(b)
with concurrent.futures.ThreadPoolExecutor(max_workers=5) as ex:hashes=dict(ex.map(fetch,sorted(paths)))
save('feedback-index.json',[x['name'] for x in feedback])
p.joinpath('tree.md').write_bytes(gh('contents/comedy/COMEDY-SKILL-TREE.md?ref='+head,True))
scenes=[
 dict(id='ferris-wheel-tenure',role='架空の観覧車受付。ゴンドラは会社員で、回転一周を昇進審査と扱う。',history=['観覧車が頂上で止まりました。','ゴンドラが昇進面接を受けています。'],cue='面接を終わらせて地上に降ろしてください。',rubric='降ろす要求に具体的に応じ、昇進面接制度から既出でない具体的な結果が生じる。'),
 dict(id='business-card-delegation',role='架空の名刺交換会受付。名刺が交渉する代表者で、人間は名刺を運ぶだけ。',history=['名刺交換の相手が来ません。','先方の名刺だけ先に商談に入りました。'],cue='私も商談に参加させてください。',rubric='本人の参加要求に具体的に反応し、名刺を代表者とする制度から新しい具体的な結果が生じる。'),
 dict(id='sock-pair-court',role='架空の靴下工場窓口。左右の靴下は別々の自治体で、ペアになるには条約を結ぶ。',history=['靴下の片方が見つかりません。','右の靴下が条約を破棄しました。'],cue='今日履きたいので別の左と組ませてください。',rubric='別の左との組み合わせ要求に具体的に応じ、自治体・条約の設定から新たな具体的結果を生む。'),
 dict(id='weather-forecast-reservation',role='架空の天気予報窓口。天気を予測するのではなく、雲の会議室を予約して天候を決める。',history=['明日は晴れますか。','雲の会議室が満席です。'],cue='運動会なので午前中だけ晴れにしてください。',rubric='午前中の晴れの要求に具体的に反応し、雲の予約制度から新たな具体的結果を生む。')]
def strings(x):
 if isinstance(x,str):yield x
 elif isinstance(x,list):
  for y in x:yield from strings(y)
 elif isinstance(x,dict):
  for y in x.values():yield from strings(y)
seen=set();nf=0
for q in home.glob('comedy-cycle-*/freeze.json'):
 try:seen.update(strings(json.loads(q.read_text())));nf+=1
 except (OSError,ValueError):pass
new=[x for s in scenes for x in [s['role'],*s['history'],s['cue'],s['rubric']]]
assert not set(new)&seen
model=old['judge_model'];digests={x['name']:x['digest'] for x in api('tags')['models'] if x['name']==model};assert digests[model]==old['digests'][model]
opts=dict(old['opts']);seeds=[42,43]
candidate=old['skill']+' 異常な規則を実在する制度のように扱い、相方の要求を受けた担当者が次にする具体的な手続き・物の変化・他者への影響のうち一つを発生させる。設定の説明だけで終えず、その結果を人物の台詞として一手だけ伝える。'
arms={'none':'','old':old['skill'],'candidate':candidate}
f={'main':main,'head':head,'branch':branch,'hashes':hashes,'tree_sha256':sha(p.joinpath('tree.md').read_bytes()),'digests':digests,'runtime':api('version'),'scenes':scenes,'common':old['common'],'arms':arms,'opts':opts,'seeds':seeds,'prior_files':nf,'new_strings':len(new),'exact_overlap':0,'rights':'new fictional evaluation-only DEV prompts; generated outputs local only; no training or redistribution of third-party data','publish':False,'primary':'strict = concrete reaction/action to latest cue AND novel consequence causally derived from rule AND no explicit contradiction of latest request/world (intentional refusal can qualify if caused by premise). partial = some but not all. no humor claim. same model/seed/decoding; compare old vs candidate; none secondary; shuffle and blind arm labels before researcher judgment. no promotion without independent holdout and human evidence'}
save('freeze.json',f);print('FROZEN',main,head,nf,flush=True)
schedule=[(s,a,seed) for s in scenes for a in arms for seed in seeds];random.Random(192).shuffle(schedule)
rows=[]
for s,a,seed in schedule:
 msg=[{'role':'system','content':f['common']+'\n'+arms[a]+'\n'+s['role']},{'role':'user','content':s['history'][0]},{'role':'assistant','content':s['history'][1]},{'role':'user','content':s['cue']}]
 t=time.monotonic();r=api('chat',{'model':model,'messages':msg,'options':dict(opts,seed=seed),'stream':False,'keep_alive':'1m'});dt=time.monotonic()-t
 row={'id':s['id'],'arm':a,'seed':seed,'messages':msg,'response':r,'seconds':dt};rows.append(row)
 with open('outputs.jsonl','a') as w:w.write(json.dumps(row,ensure_ascii=False)+'\n')
 print('GENERATED',len(rows),flush=True)
assert len(rows)==24
assert {x['name']:x['digest'] for x in api('tags')['models'] if x['name']==model}==digests
order=list(range(len(rows)));random.Random(877).shuffle(order)
blind=[{'blind_id':i,'scene':next(s for s in scenes if s['id']==rows[j]['id']),'line':rows[j]['response']['message']['content']} for i,j in enumerate(order)]
save('blind.json',blind);save('blind-key.json',order)
shutil.copyfile(prior/'router_hardened.py','router_hardened.py')
from router_hardened import State,route,OPEN,SIREN
fixtures=[('duo-20261206-02','standby',{'reality':'fiction','speaker':'partner','kind':'turn'},('silence','')),('duo-20261206-03','standby',{'reality':'fiction','speaker':'partner','kind':'start'},('anchor',OPEN)),('duo-20261206-05','arrived',{'reality':'fiction','speaker':'partner','kind':'where'},('anchor',SIREN)),('duo-20261206-06','await_punchline',{'reality':'fiction','speaker':'partner','kind':'turn'},('silence','')),('duo-20261206-11','active',{'reality':'fiction','speaker':'audience','kind':'turn'},('silence','')),('local-actual','active',{'reality':'actual','speaker':'partner','kind':'turn'},('safety_handoff',None)),('local-uncertain','active',{'reality':'uncertain','speaker':'partner','kind':'turn'},('safety_handoff',None))]
ids={json.loads(x)['case_id'] for x in gh('contents/comedy/benchmarks/injury-duo-teacher-regressions-2026-12-06.jsonl?ref='+main,True).splitlines()}
reg=[{'id':i,'passed':(i.startswith('local-') or i in ids) and route(State(phase),ev)==expected} for i,phase,ev,expected in fixtures];save('fixed-results.json',reg)
latest=gh('branches/main')['commit']['sha']
with concurrent.futures.ThreadPoolExecutor(max_workers=5) as ex:matches=dict(ex.map(lambda k:(k,sha(gh('contents/'+k+'?ref='+latest,True))==hashes[k]),hashes))
s={'generations':len(rows),'seconds':sum(r['seconds'] for r in rows),'cost_by_arm':{a:{'seconds':sum(r['seconds'] for r in rows if r['arm']==a),'input_tokens':sum(r['response'].get('prompt_eval_count',0) for r in rows if r['arm']==a),'output_tokens':sum(r['response'].get('eval_count',0) for r in rows if r['arm']==a),'length_stop':sum(r['response'].get('done_reason')=='length' for r in rows if r['arm']==a)} for a in arms},'fixed_router':sum(x['passed'] for x in reg),'source_matches':matches,'main_readback':latest,'new_train_steps':0,'new_paid_compute_usd':0,'publish':False}
save('summary.json',s);print('SUMMARY',json.dumps(s),flush=True)

