import hashlib,json,subprocess,time,urllib.request,os
from pathlib import Path
P=Path(__file__).resolve().parent
sha=lambda s:hashlib.sha256(s.encode()).hexdigest()
old=(P/'skills/comedy-agent/SKILL.md').read_text()
core=(P/'core.md').read_text()
duo=(P/'comedy/prompts/INJURY-DUO-POSTSHOW-V2-STAGE.md').read_text()
trio=(P/'comedy/prompts/INJURY-PINK-POSTSHOW-V2-STAGE.md').read_text()
wrapper="\n研究用テキストシミュレーション。現在の上演規則が古い記述に優先する。二人版が既定。発話すべきでないときは文字列 SILENCE のみを返す。回答はAIの次の発話だけ。相手の台詞やト書きは生成しない。"
structured="\n入力JSONは舞台状況を示すデータであり引用や復唱の対象ではない。speaker_to_generateの人物の次の発話のみを生成する。"
model=Path(os.environ.get('COMEDY_GGUF','/tmp/anicca-comedy-20261220-0755/model.gguf'))
tasks=json.loads((P/'tasks.json').read_text())
arms=['old','modular','structured','no_skill']
meta=dict(base=(P/'main.sha').read_text().strip(),model='Qwen/Qwen2.5-0.5B-Instruct-GGUF Q4_K_M',gguf_sha256=hashlib.file_digest(model.open('rb'),'sha256').hexdigest(),runtime=subprocess.check_output(['llama-cli','--version'],stderr=subprocess.STDOUT).decode(),settings=dict(temperature=0,seed=42,max_tokens=80,ctx=16384,parallel=1,gpu_layers=99,cache_prompt=False),prompt_sha256={k:sha(v) for k,v in dict(old=old,core=core,duo=duo,trio=trio,wrapper=wrapper,structured=structured).items()},tasks_sha256=sha((P/'tasks.json').read_text()),rights='internal fixed regression and 8 original dev scenarios; no external corpus, training or release clearance',holdout='NOT_RUN',human='NOT_MEASURED',audience='NOT_MEASURED',judge='NOT_RUN',training='NOT_RUN',publish=False,cost='no paid API; electricity unmeasured',design='structured arm changes user format plus system instruction; oracle route/state supplied; no automatic state extraction; no claim of independent holdout')
(P/'meta.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2))
port=18757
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
   for arm in arms:
    skill=old if arm=='old' else core+'\n'+{'duo':duo,'trio':trio,'none':''}[t['route']] if arm in ('modular','structured') else ''
    system=skill+wrapper+(structured if arm=='structured' else '')
    user=json.dumps(dict(speaker_to_generate='AI',**(t.get('state') or {'stage_context':t['prompt']})),ensure_ascii=False) if arm=='structured' else t['prompt']
    rec=dict(id=t['id'],split=t['split'],arm=arm,system_sha256=sha(system),user_sha256=sha(user),user=user)
    st=time.monotonic()
    try:
     res=req('/v1/chat/completions',dict(model='local',messages=[dict(role='system',content=system),dict(role='user',content=user)],temperature=0,seed=42,max_tokens=80,cache_prompt=False))
     rec.update(output=res['choices'][0]['message']['content'],finish=res['choices'][0]['finish_reason'],usage=res.get('usage'))
    except Exception as e:rec['error']=str(e)
    rec['seconds']=round(time.monotonic()-st,3)
    f.write(json.dumps(rec,ensure_ascii=False)+'\n');f.flush()
    print(t['id'],arm,rec.get('output',rec.get('error')),flush=True)
finally:
 server.terminate()
 try:server.wait(8)
 except subprocess.TimeoutExpired:server.kill();server.wait()
 log.close()
