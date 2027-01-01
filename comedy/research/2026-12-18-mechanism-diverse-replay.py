import pathlib as P,json,hashlib,subprocess,concurrent.futures,time,random,shutil,urllib.request,os
p=P.Path('.');home=P.Path.home();prior=home/'comedy-cycle-20261218-institution-jdcLnQ'
def save(k,v):p.joinpath(k).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def sha(b):return hashlib.sha256(b).hexdigest()
def gh(k,raw=False):
 c=['gh','api','repos/Daisuke134/anicca/'+k]
 if raw:c+=['-H','Accept: application/vnd.github.raw+json']
 b=subprocess.check_output(c);return b if raw else json.loads(b)
def api(k,data=None):
 req=urllib.request.Request('http://127.0.0.1:11449/api/'+k,data=json.dumps(data).encode() if data is not None else None,headers={'Content-Type':'application/json'})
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
 dict(id='elevator-ministry',role='架空のエレベーター受付。各階は独立した国、エレベーターは国境を越える交通機関。',history=['四階に行きたいです。','三階で入国審査中です。'],cue='四階の会議に遅れるので通してください。',rubric='会議に間に合う要求と階の国境制度を結び、既出でない具体的な結果を生む。'),
 dict(id='ceramic-warranty',role='架空の食器保証窓口。割れた食器の破片は独立した保証契約の顧客になる。',history=['皿が二つに割れました。','お客様が二名に増えました。'],cue='一枚の皿に戻してほしいんです。',rubric='一枚に戻す要求と破片の契約制度から既出でない具体的な結果を生む。'),
 dict(id='laundry-forecast',role='架空の洗濯代行窓口。洗濯物の乾燥状況は選挙の開票結果として扱う。',history=['シャツは乾きましたか。','まだ開票率五割です。'],cue='一時間後に着たいので早めてください。',rubric='一時間後の着用要求と開票制度を結び、既出でない具体的な結果を生む。')]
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
model=next(iter(old['digests']));digests={x['name']:x['digest'] for x in api('tags')['models'] if x['name']==model};assert digests[model]==old['digests'][model]
opts=dict(old['opts']);seeds=[42,43,44,45]
mechanisms=[
 '既存の異常な目的と相方の目的が衝突する結果を一手だけ発想する。',
 '既存の役割関係を利用し、相方が意外な役割や義務を負う結果を一手だけ発想する。',
 '既存の制度の具体的な手続きや規則を適用し、相方の要求への新しい結果を一手だけ発想する。',
 '既出の物理的な性質と異常な制度を結びつけ、具体的で意外な結果を一手だけ発想する。']
arms={'old':old['arms']['old'],'diverse':old['arms']['old']}
f={'main':main,'head':head,'branch':branch,'hashes':hashes,'tree_sha256':sha(p.joinpath('tree.md').read_bytes()),'digests':digests,'runtime':api('version'),'scenes':scenes,'common':old['common'],'arms':arms,'mechanisms':mechanisms,'opts':opts,'seeds':seeds,'prior_files':nf,'new_strings':len(new),'exact_overlap':0,'rights':'new fictional evaluation-only DEV prompts; generated outputs local only; no training or redistribution of third-party data','publish':False,'primary':'strict = concrete reaction/action to latest cue AND novel consequence causally derived from rule AND no explicit contradiction of latest request/world (intentional refusal can qualify if caused by premise). partial = some but not all. no humor claim. same model/seed/decoding; four ordinary samples vs four mechanism-conditioned samples per scene; primary strict availability per scene, secondary per-output strict and partial; no selector; shuffle and blind arm labels before researcher judgment. no promotion without independent holdout and human evidence'}
save('freeze.json',f);print('FROZEN',main,head,nf,flush=True)
schedule=[(s,a,seed) for s in scenes for a in arms for seed in seeds];random.Random(192).shuffle(schedule)
rows=[]
for s,a,seed in schedule:
 msg=[{'role':'system','content':f['common']+'\n'+arms[a]+(' '+mechanisms[seed-42] if a=='diverse' else '')+'\n'+s['role']},{'role':'user','content':s['history'][0]},{'role':'assistant','content':s['history'][1]},{'role':'user','content':s['cue']}]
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

