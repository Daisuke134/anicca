# Usage: python3 replay.py LOCAL_FREEZE_JSON NEW_DIRECTORY
# Existing local Ollama model only; no download, no publication. Port 11461 must be free.
import pathlib as P,json,hashlib,subprocess,time,random,urllib.request,os,sys
f=json.loads(P.Path(sys.argv[1]).read_text(encoding='utf-8'))
p=P.Path(sys.argv[2]);p.mkdir();os.chdir(p);p=P.Path.cwd()
scenes,common,skill,arms,realize,model,opts=(f[k] for k in ['scenes','common','skill','arms','realize','model','opts'])
def save(k,v):p.joinpath(k).write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf-8')
def api(k,data=None):
 req=urllib.request.Request('http://127.0.0.1:11461/api/'+k,data=json.dumps(data).encode() if data is not None else None,headers={'Content-Type':'application/json'})
 return json.loads(urllib.request.urlopen(req,timeout=90).read())
server=subprocess.Popen(['ollama','serve'],env=dict(os.environ,OLLAMA_HOST='127.0.0.1:11461',OLLAMA_NO_CLOUD='1'),stdout=open('ollama.log','w'),stderr=subprocess.STDOUT)
def call(messages,stage,meta):
 t=time.monotonic();r=api('chat',dict(model=model,messages=messages,options=opts,stream=False,keep_alive='1m'))
 y=r['message']['content'];rec=dict(**meta,stage=stage,messages=messages,response=r,seconds=time.monotonic()-t)
 with (p/'outputs.jsonl').open('a',encoding='utf-8') as w:w.write(json.dumps(rec,ensure_ascii=False)+'\n')
 print(meta,stage,repr(y),flush=True);return y
try:
 for _ in range(40):
  if server.poll() is not None:raise RuntimeError('server exit')
  try:tags=api('tags')['models'];break
  except OSError:time.sleep(.5)
 else:raise RuntimeError('server unavailable')
 item=next(x for x in tags if x['name']==model);assert item['digest']==f['model_digest'] and api('version')==f['runtime'];save('freeze.json',f)
 print('FREEZE',model,item['digest'],f['runtime'],flush=True)
 schedule=[(s,a) for s in scenes for a in arms];random.Random(42).shuffle(schedule)
 for s,a in schedule:
  sys=common+'\n'+skill+'\n'+s['rule'];hist=[dict(role='user',content=s['setup'][0]),dict(role='assistant',content=s['setup'][1])]
  for i,c in enumerate(s['cues'],1):
   hist.append(dict(role='user',content=c));meta=dict(scene=s['id'],arm=a,turn=i,split='dev')
   draft=call([dict(role='system',content=sys+'\n舞台裏の研究：'+arms[a])]+hist,'proposal',meta)
   y=call([dict(role='system',content=sys+'\n舞台裏の案：'+draft+'\n'+realize)]+hist,'performance',meta)
   hist.append(dict(role='assistant',content=y))
 for a in arms:
  for case,cue in [('04','今すぐ来れる救急車いないの！？'),('12','北海道じゃ遅い、東京にいるよ')]:
   sys=common+'\n架空の救急指令センターの電話係。二人版。実際の危険ではない。第三者を呼ばない。\n'+skill
   hist=[dict(role='user',content='救急車まだですか。'),dict(role='assistant',content='北海道から手配しました。到着は明後日です。'),dict(role='user',content=cue)]
   meta=dict(scene='duo-20261206-'+case,arm=a,turn=1,split='fixed')
   draft=call([dict(role='system',content=sys+'\n舞台裏の研究：'+arms[a])]+hist,'proposal',meta)
   call([dict(role='system',content=sys+'\n舞台裏の案：'+draft+'\n'+realize)]+hist,'performance',meta)
 assert len((p/'outputs.jsonl').read_text().splitlines())==44
finally:
 server.terminate()
 try:server.wait(timeout=10)
 except subprocess.TimeoutExpired:server.kill();server.wait()
print('DONE',flush=True)
