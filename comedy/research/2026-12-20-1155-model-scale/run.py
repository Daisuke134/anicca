import hashlib,json,subprocess,time,urllib.request,os,sys
from pathlib import Path
from controller import gate
P=Path(__file__).resolve().parent
sha=lambda s:hashlib.sha256(s.encode()).hexdigest()
old=(P/'skills/comedy-agent/SKILL.md').read_text()
core=(P/'core.md').read_text()
duo=(P/'comedy/prompts/INJURY-DUO-POSTSHOW-V2-STAGE.md').read_text()
trio=(P/'comedy/prompts/INJURY-PINK-POSTSHOW-V2-STAGE.md').read_text()
wrapper='\n研究用テキストシミュレーション。現在の上演規則が古い記述に優先する。二人版が既定。発話すべきでないときは文字列 SILENCE のみを返す。回答はAIの次の発話だけ。相手の台詞やト書きは生成しない。'
tasks=json.loads((P/'tasks.json').read_text())
settings=dict(temperature=0,seed=42,max_tokens=80,cache_prompt=False)
label=sys.argv[1]; model=Path(sys.argv[2]); port=18759
meta=dict(base=(P/'main.sha').read_text().strip(),model=label,gguf_sha256=hashlib.file_digest(model.open('rb'),'sha256').hexdigest(),runtime=subprocess.check_output(['llama-cli','--version'],stderr=subprocess.STDOUT).decode(),settings=settings,ctx=16384,gpu_layers=99,port=port,hashes={k:sha(v) for k,v in dict(old=old,core=core,duo=duo,trio=trio,wrapper=wrapper,tasks=(P/'tasks.json').read_text(),controller=(P/'controller.py').read_text()).items()},source_hashes={str(f.relative_to(P)):hashlib.sha256(f.read_bytes()).hexdigest() for folder in ('comedy','skills') for f in (P/folder).rglob('*') if f.is_file()},rights='existing public fixed regression; newly authored development prompts; no external data or training; no publication clearance',human='NOT_MEASURED',judge='NOT_RUN',audience='NOT_MEASURED',holdout='NOT_RUN',training='NOT_RUN',publish=False,cost='no paid API; electricity unmeasured',design='fixed gates use supplied events; all model calls independent; matched Q4_K_M inference; model scale and checkpoint differ')
(P/f'meta-{label}.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2))
log=(P/f'server-{label}.log').open('w')
server=subprocess.Popen(['llama-server','-m',str(model),'--host','127.0.0.1','--port',str(port),'-c','16384','-np','1','-ngl','99','--no-webui'],stdout=log,stderr=log)
def req(path,data=None):
 r=urllib.request.Request(f'http://127.0.0.1:{port}'+path,data=None if data is None else json.dumps(data).encode(),headers={'Content-Type':'application/json'})
 with urllib.request.urlopen(r,timeout=75) as f:return json.load(f)
try:
 for _ in range(45):
  if server.poll() is not None:raise RuntimeError('server exited')
  try:
   if req('/health').get('status')=='ok':break
  except Exception:time.sleep(1)
 else:raise RuntimeError('health timeout')
 with (P/f'responses-{label}.jsonl').open('w') as f:
  for t in tasks:
   arms=['old','modular','hybrid','no_skill'] if t['split']=='fixed' else ['old','modular','no_skill']
   for arm in arms:
    system=(old if arm=='old' else '' if arm=='no_skill' else core+'\n'+{'duo':duo,'trio':trio,'none':''}[t['route']])+wrapper
    user=t['prompt']
    decision,out,nextphase=gate(t['route'],*t['event']) if arm=='hybrid' else ('GENERATE',None,None)
    rec=dict(model=label,id=t['id'],split=t['split'],arm=arm,system_sha256=sha(system),user_sha256=sha(user),decision=decision,nextphase=nextphase,model_call=decision=='GENERATE')
    st=time.monotonic()
    try:
     if decision=='GENERATE':
      res=req('/v1/chat/completions',dict(model='local',messages=[dict(role='system',content=system),dict(role='user',content=user)],**settings))
      rec.update(output=res['choices'][0]['message']['content'],finish=res['choices'][0]['finish_reason'],usage=res.get('usage'))
     else:rec.update(output=out,finish='controller')
    except Exception as e:rec['error']=str(e)
    rec['seconds']=round(time.monotonic()-st,4)
    f.write(json.dumps(rec,ensure_ascii=False)+'\n');f.flush()
    print(label,t['id'],arm,rec.get('output',rec.get('error')),flush=True)
finally:
 server.terminate()
 try:server.wait(8)
 except subprocess.TimeoutExpired:server.kill();server.wait()
 log.close()

