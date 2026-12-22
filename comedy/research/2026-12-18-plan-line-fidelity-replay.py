"""Run: python3 replay.py LOCAL_FREEZE_JSON NEW_DIRECTORY. Existing local matching model only; no downloads, publishing or grading. Port 11459 must be unused."""
import pathlib as P,json,subprocess,time,random,urllib.request,os,sys
f=json.loads(P.Path(sys.argv[1]).read_text(encoding='utf-8'));p=P.Path(sys.argv[2]);p.mkdir();os.chdir(p);p=P.Path.cwd()
scenes=f['scenes'];arms=f['arms']
def save(k,v):p.joinpath(k).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def api(k,data=None):
 req=urllib.request.Request('http://127.0.0.1:11459/api/'+k,data=json.dumps(data).encode() if data is not None else None,headers={'Content-Type':'application/json'})
 return json.loads(urllib.request.urlopen(req,timeout=90).read())
model=next(iter(f['digests']))
server=subprocess.Popen(['ollama','serve'],env=dict(os.environ,OLLAMA_HOST='127.0.0.1:11459',OLLAMA_NO_CLOUD='1'),stdout=open('ollama.log','w'),stderr=subprocess.STDOUT)
try:
 for _ in range(40):
  if server.poll() is not None:raise RuntimeError('server exit')
  try:
   digests={x['name']:x['digest'] for x in api('tags')['models'] if x['name']==model};break
  except OSError:time.sleep(.5)
 else:raise RuntimeError('server unavailable')
 assert digests==f['digests'] and api('version')==f['runtime']
 schedule=[(s,a,seed) for s in scenes for a in arms for seed in f['seeds']];random.Random(953).shuffle(schedule);rows=[]
 for s,a,seed in schedule:
  prompt=f['common']+'\n'+f['base']+'\n'+s['role']+'\n舞台裏の状態メモ：'+s['note']+arms[a].format(plan=s['plan'])
  msg=[{'role':'system','content':prompt}]+[{'role':'user' if i%2==0 else 'assistant','content':v} for i,v in enumerate(s['history'])]+[{'role':'user','content':s['cue']}]
  t=time.monotonic();r=api('chat',{'model':model,'messages':msg,'options':dict(f['opts'],seed=seed),'stream':False,'keep_alive':'1m'})
  rows.append(dict(id=s['id'],arm=a,seed=seed,messages=msg,response=r,seconds=time.monotonic()-t))
  with open('outputs.jsonl','a',encoding='utf-8') as w:w.write(json.dumps(rows[-1],ensure_ascii=False)+'\n')
  print('GEN',len(rows),flush=True)
 assert len(rows)==24 and {x['name']:x['digest'] for x in api('tags')['models'] if x['name']==model}==digests
finally:
 server.terminate()
 try:server.wait(timeout=10)
 except subprocess.TimeoutExpired:server.kill();server.wait()
order=list(range(len(rows)));random.Random(125).shuffle(order)
save('blind.json',[{'blind_id':i,'id':rows[j]['id'],'line':rows[j]['response']['message']['content']} for i,j in enumerate(order)]);save('blind-key.json',order)
