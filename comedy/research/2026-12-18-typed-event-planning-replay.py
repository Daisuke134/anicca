# python3 replay.py LOCAL_FREEZE_JSON LOCAL_FIXED_ADAPTED_JSON NEW_DIRECTORY
# Local Ollama model only; no download or public data retrieval. Requires port 11461 free.
import pathlib as P,json,hashlib,subprocess,time,random,urllib.request,os,sys
f=json.loads(P.Path(sys.argv[1]).read_text(encoding='utf-8'))
f['fixed_adapted']=json.loads(P.Path(sys.argv[2]).read_text(encoding='utf-8'))
p=P.Path(sys.argv[3]);p.mkdir();p=p.resolve()
def api(k,data=None):
 req=urllib.request.Request('http://127.0.0.1:11461/api/'+k,data=json.dumps(data).encode() if data is not None else None,headers={'Content-Type':'application/json'})
 return json.loads(urllib.request.urlopen(req,timeout=90).read())
def execute(f,p):
 model=f['model'];opts=f['opts'];common=f['common'];skill=f['skill'];plan=f['plan'];backstage=f['backstage'];schema=f['schema'];realize=f['realize']
 # Refuse to use an existing process on the research port.
 import socket
 with socket.socket() as sock:
  sock.settimeout(.2)
  if sock.connect_ex(('127.0.0.1',11461))==0:raise RuntimeError('port occupied')
 server=subprocess.Popen(['ollama','serve'],env=dict(os.environ,OLLAMA_HOST='127.0.0.1:11461',OLLAMA_NO_CLOUD='1'),stdout=open(p/'ollama.log','w'),stderr=subprocess.STDOUT)
 def call(messages,stage,meta,fmt=None):
  t=time.monotonic();payload=dict(model=model,messages=messages,options=opts,stream=False,keep_alive='1m')
  if fmt is not None:payload['format']=fmt
  r=api('chat',payload);y=r['message']['content']
  rec=dict(**meta,stage=stage,messages=messages,format=fmt,response=r,seconds=time.monotonic()-t)
  with (p/'outputs.jsonl').open('a',encoding='utf-8') as w:w.write(json.dumps(rec,ensure_ascii=False)+'\n')
  print(meta,stage,repr(y),flush=True);return y
 try:
  for _ in range(40):
   if server.poll() is not None:raise RuntimeError('server exit')
   try:tags=api('tags')['models'];break
   except OSError:time.sleep(.5)
  else:raise RuntimeError('server unavailable')
  item=next(x for x in tags if x['name']==model)
  assert item['digest']==f['model_digest'] and api('version')==f['runtime']
  print('MODEL VERIFIED',item['digest'],flush=True)
  fixed=f['fixed_adapted']
  schedule=[(s,a,'dev') for s in f['scenes'] for a in f['arms']]+[(s,a,'fixed') for s in fixed for a in f['arms']]
  random.Random(42).shuffle(schedule)
  for s,a,split in schedule:
   sys=common+'\n'+skill+'\n'+s['rule'];hist=[dict(role='user',content=s['setup'][0]),dict(role='assistant',content=s['setup'][1])]
   for i,c in enumerate(s['cues'],1):
    hist.append(dict(role='user',content=c));meta=dict(scene=s['id'],arm=a,turn=i,split=split)
    prompt=(sys if a=='shared' else backstage+'\n'+skill+'\n'+s['rule'])+'\n舞台裏の研究：'+plan
    proposal=call([dict(role='system',content=prompt)]+hist,'proposal',meta,schema if a=='typed' else None)
    y=call([dict(role='system',content=sys+'\n舞台裏の案：'+proposal+'\n'+realize)]+hist,'performance',meta)
    hist.append(dict(role='assistant',content=y))
  assert len((p/'outputs.jsonl').read_text().splitlines())==48
 finally:
  server.terminate()
  try:server.wait(timeout=10)
  except subprocess.TimeoutExpired:server.kill();server.wait()
 print('DONE',flush=True)
execute(f,p)

