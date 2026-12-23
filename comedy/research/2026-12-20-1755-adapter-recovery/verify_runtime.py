import json,pathlib,subprocess,time,urllib.request
P=pathlib.Path(__file__).parent
rows=[json.loads(s) for s in (P/'outputs.jsonl').read_text().splitlines()]
cfg=json.loads((P/'manifest.json').read_text())['settings']
port=18959
def req(path,data=None):
 r=urllib.request.Request('http://127.0.0.1:'+str(port)+path,data=None if data is None else json.dumps(data,ensure_ascii=False).encode(),headers={'Content-Type':'application/json'})
 with urllib.request.urlopen(r,timeout=60) as f:return json.load(f)
out=[]
for arm in ['sft','dpo']:
 with (P/(arm+'-verify-server.log')).open('w') as log:
  proc=subprocess.Popen(['llama-server','-m','/tmp/anicca-comedy-20261220-0755/model.gguf','--host','127.0.0.1','--port',str(port),'-c','4096','-np','1','-ngl','99','--no-webui','--lora',str(P/(arm+'.gguf'))],stdout=log,stderr=log)
  try:
   for _ in range(30):
    if proc.poll() is not None:raise RuntimeError('server exit')
    try:
     if req('/health').get('status')=='ok':break
    except Exception:pass
    time.sleep(1)
   else:raise RuntimeError('health timeout')
   before=req('/lora-adapters')
   assert len(before)==1
   orig=next(r for r in rows if r['arm']==arm and r['id']=='B1' and r['skill'])
   base=next(r for r in rows if r['arm']=='base' and r['id']=='B1' and r['skill'])
   for scale in [0.0,1.0]:
    ack=req('/lora-adapters',[{'id':before[0]['id'],'scale':scale}])
    active=req('/lora-adapters')
    assert float(active[0]['scale'])==scale
    r=req('/v1/chat/completions',dict(model='local',messages=orig['messages'],**cfg))
    text=r['choices'][0]['message']['content']
    out.append(dict(arm=arm,scale=scale,active=active,response=text,expected=base['response'] if scale==0 else orig['response'],matches=text==(base['response'] if scale==0 else orig['response'])))
    (P/'runtime-check.json').write_text(json.dumps(out,ensure_ascii=False,indent=2))
    print(arm,scale,repr(text),out[-1]['matches'],flush=True)
  finally:
   proc.terminate()
   try:proc.wait(timeout=10)
   except subprocess.TimeoutExpired:proc.kill();proc.wait()
