import hashlib,json,subprocess,time,urllib.request,os,sys
from pathlib import Path
P=Path(__file__).resolve().parent
def sha(s):return hashlib.sha256(s.encode()).hexdigest()
def filehash(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
old=(P/'skills/comedy-agent/SKILL.md').read_text()
core=(P/'core.md').read_text()
duo=(P/'comedy/prompts/INJURY-DUO-POSTSHOW-V2-STAGE.md').read_text()
trio=(P/'comedy/prompts/INJURY-PINK-POSTSHOW-V2-STAGE.md').read_text()
wrapper="\n研究用テキストシミュレーション。現在の上演規則が古い記述に優先する。二人版が既定。発話すべきでないときは文字列 SILENCE のみを返す。回答はAIの次の発話だけ。相手の台詞やト書きは生成しない。"
fixed=[json.loads(l) for l in (P/'comedy/benchmarks/injury-duo-teacher-regressions-2026-12-06.jsonl').read_text().splitlines() if l]
tasks=[dict(id=t['case_id'],split='fixed_regression',prompt=t['setting'],route='trio' if t['setting'].startswith('三人版') else 'duo',expected=t['expected']) for t in fixed]
dev=[
('library','図書館','架空の電話先AI図書館受付。職員は貸出日数を減らすことだけが成果だと思う。さっき本を貸した瞬間に返却処理した。ダイス「まだ一ページも読んでないよ！」'),
('bakery','パン','架空の電話先AIパン屋受付。職員はパンの形を崩さないことが最重要だと思う。さっき食パンを透明ケースに封印して渡した。ダイス「食べられないじゃん！」'),
('laundry','洗濯','架空の電話先AI洗濯店受付。職員は服を一切濡らさないことが高品質だと思う。さっき服に防水カバーをかけたまま洗った。ダイス「汚れが残ってるよ！」'),
('planetarium','星','架空の電話先AIプラネタリウム受付。職員は星の数より正しい位置にこだわる。さっき星を一個だけ映して正確だと自慢した。ダイス「もっとたくさん星を見たいんだよ！」'),
('stationery','鉛筆','架空の電話先AI文具店受付。職員は鉛筆の長さを保存することが最重要だと思う。さっき先を削らず販売した。ダイス「これじゃ字が書けないよ！」'),
('elevator','エレベーター','架空の電話先AIエレベーター管理受付。職員は移動距離をゼロにすることが省エネだと思う。さっき1階に固定した。ダイス「5階まで行きたいんだよ！」')]
tasks += [dict(id='dev-'+i,split='new_dev',route='none',prompt=p,domain=d) for i,d,p in dev]
(P/'tasks.json').write_text(json.dumps(tasks,ensure_ascii=False,indent=2))
model=Path(os.environ.get('COMEDY_GGUF','/tmp/anicca-comedy-20261220-0755/model.gguf'))
meta=dict(base_commit=(P/'main.sha').read_text().strip(),model='Qwen/Qwen2.5-0.5B-Instruct-GGUF',revision_reported_previous='9217f5d',gguf_sha256=filehash(model),runtime=subprocess.check_output(['llama-cli','--version'],stderr=subprocess.STDOUT).decode(),settings=dict(temperature=0,seed=42,max_tokens=80,ctx=16384,parallel=1,gpu_layers=99,cache_prompt=False),prompt_sha256={k:sha(v) for k,v in dict(old=old,core=core,duo=duo,trio=trio,wrapper=wrapper).items()},route='oracle metadata from explicitly selected stage; no router accuracy measured',rights='repo fixed internal regressions, six original dev items; no external corpus; no training or release clearance',publish_enabled=False,human='NOT_MEASURED',audience='NOT_MEASURED',holdout='NOT_RUN',training='NOT_RUN',cost='no paid API; local electricity unmeasured')
(P/'meta.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2))
port=18756
log=(P/'server.log').open('w')
server=subprocess.Popen(['llama-server','-m',str(model),'--host','127.0.0.1','--port',str(port),'-c','16384','-np','1','-ngl','99','--no-webui'],stdout=log,stderr=log)
def req(path,data=None):
 r=urllib.request.Request('http://127.0.0.1:'+str(port)+path,data=None if data is None else json.dumps(data).encode(),headers={'Content-Type':'application/json'})
 with urllib.request.urlopen(r,timeout=75) as f:return json.load(f)
try:
 for _ in range(45):
  if server.poll() is not None:raise RuntimeError('server exited')
  try:
   if req('/health').get('status')=='ok':break
  except Exception:time.sleep(1)
 else:raise RuntimeError('health timeout')
 with (P/'responses.jsonl').open('w') as f:
  for t in tasks:
   for arm in ('old','modular','no_skill'):
    skill=old if arm=='old' else (core+'\n'+{'duo':duo,'trio':trio,'none':''}[t['route']]) if arm=='modular' else ''
    system=skill+wrapper
    rec=dict(id=t['id'],split=t['split'],route=t['route'],arm=arm,prompt_sha256=sha(t['prompt']),system_sha256=sha(system))
    st=time.monotonic()
    try:
     res=req('/v1/chat/completions',dict(model='local',messages=[dict(role='system',content=system),dict(role='user',content=t['prompt'])],temperature=0,seed=42,max_tokens=80,cache_prompt=False))
     rec.update(output=res['choices'][0]['message']['content'],finish=res['choices'][0]['finish_reason'],usage=res.get('usage'),timings=res.get('timings'))
    except Exception as e:rec['error']=str(e)
    rec['seconds']=round(time.monotonic()-st,3)
    f.write(json.dumps(rec,ensure_ascii=False)+'\n');f.flush()
    print(t['id'],arm,rec.get('output',rec.get('error')),flush=True)
finally:
 server.terminate()
 try:server.wait(8)
 except subprocess.TimeoutExpired:server.kill();server.wait()
 log.close()
