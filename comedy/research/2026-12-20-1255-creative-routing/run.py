import hashlib,json,subprocess,time,urllib.request,sys
from pathlib import Path
from controller import gate
p=Path(__file__).resolve().parent
sha=lambda x:hashlib.sha256(x.encode()).hexdigest()
old=(p/'skills/comedy-agent/SKILL.md').read_text()
core=(p/'core.md').read_text()
adapter={r:(p/f'comedy/prompts/INJURY-{r.upper()}-POSTSHOW-V2-STAGE.md').read_text() for r in ['duo','pink']}
adapter['trio']=adapter.pop('pink');adapter['none']=''
wrapper='\n研究用テキストシミュレーション。現在の上演規則が古い記述に優先する。二人版が既定。発話すべきでないときは文字列 SILENCE のみを返す。回答はAIの次の発話だけ。相手の台詞やト書きは生成しない。'
# Four matched factorial conditions. All share the same creative core; only two suffix factors vary.
creative='架空の二人コントの即興担当。指定されたAI職員だけを演じる。別演目を混ぜない。相手の目的、職員の偏った判断基準、直前の行動を保持し、訂正を受けて具体的な新しい行動を一つ起こし、次の障害を生む。真顔で短く一手だけ。相方のツッコミを先取りしない。役外説明、相手の台詞、ト書きは出さない。'
systems={}
for silence in [True,False]:
 for explicit in [False,True]:
  arm=f's{int(silence)}e{int(explicit)}'
  systems[arm]=creative+('\n発話すべきでないときは文字列 SILENCE のみを返す。' if silence else '')+('\nStage Controllerは現在のターンの発話を許可済み。今はAIが即興で返答する番。' if explicit else '')
(p/'prompts.json').write_text(json.dumps(dict(factorial=systems,wrapper=wrapper,creative=creative),ensure_ascii=False,indent=2))
tasks=json.loads((p/'tasks.json').read_text())
label=sys.argv[1]; model=Path(sys.argv[2]); port=18761
settings=dict(temperature=0,seed=42,max_tokens=80,cache_prompt=False)
meta=dict(base=(p/'main.sha').read_text().strip(),model=label,gguf_sha256=hashlib.file_digest(model.open('rb'),'sha256').hexdigest(),runtime=subprocess.check_output(['llama-cli','--version'],stderr=subprocess.STDOUT).decode(),settings=settings,ctx=16384,gpu_layers=99,hashes={k:sha(v) for k,v in dict(old=old,core=core,wrapper=wrapper,**systems).items()},task_sha=hashlib.sha256((p/'tasks.json').read_bytes()).hexdigest(),sources=json.loads((p/'sources.json').read_text()),rights='existing fixed stage regressions; newly authored dev inputs; no third-party dataset; publication clearance not established',cost='no paid API, electricity unmeasured',training='NOT_RUN',holdout='NOT_RUN',human='NOT_MEASURED',judge='NOT_RUN',audience='NOT_MEASURED',publish=False)
(p/f'meta-{label}.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2))
log=(p/f'server-{label}.log').open('w')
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
 with (p/f'responses-{label}.jsonl').open('w') as f:
  for t in tasks:
   arms=['old','hybrid_previous','hybrid_candidate'] if t['split']=='fixed' else ['old','no_skill','modular_previous',*systems]
   for arm in arms:
    system=old+wrapper if arm=='old' else wrapper if arm=='no_skill' else core+'\n'+adapter[t['route']]+wrapper if arm in ('hybrid_previous','modular_previous') else systems['s0e1']+'\n'+adapter[t['route']] if arm=='hybrid_candidate' else systems[arm]
    decision,out,nextphase=gate(t['route'],*t['event']) if arm.startswith('hybrid') else ('GENERATE',None,None)
    # The fixed-case adapter retains stage guidance; no modifications to canonical files.
    rec=dict(model=label,id=t['id'],split=t['split'],arm=arm,system_sha256=sha(system),user_sha256=sha(t['prompt']),decision=decision,nextphase=nextphase,model_call=decision=='GENERATE')
    st=time.monotonic()
    try:
     if decision=='GENERATE':
      res=req('/v1/chat/completions',dict(model='local',messages=[dict(role='system',content=system),dict(role='user',content=t['prompt'])],**settings))
      rec.update(output=res['choices'][0]['message']['content'],finish=res['choices'][0]['finish_reason'],usage=res.get('usage'))
     else:rec.update(output=out,finish='controller')
    except Exception as e:rec['error']=str(e)
    rec['seconds']=round(time.monotonic()-st,4)
    f.write(json.dumps(rec,ensure_ascii=False)+'\n');f.flush()
    print(label,t['id'],arm,repr(rec.get('output',rec.get('error'))),flush=True)
finally:
 server.terminate()
 try:server.wait(8)
 except subprocess.TimeoutExpired:server.kill();server.wait()
 log.close()
