"""Local replay: python3 replay.py LOCAL_FREEZE_JSON NEW_DIRECTORY.
Requires matching existing Ollama model, no download or cloud; local port 11459 must be free.
No external data, posting, grading, or stage-router tests."""
import pathlib as P,json,subprocess,time,random,urllib.request,os,sys
f=json.loads(P.Path(sys.argv[1]).read_text());p=P.Path(sys.argv[2]);p.mkdir();os.chdir(p);p=P.Path('.')
def save(k,v):p.joinpath(k).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def api(k,data=None):
 req=urllib.request.Request('http://127.0.0.1:11459/api/'+k,data=json.dumps(data).encode() if data is not None else None,headers={'Content-Type':'application/json'})
 return json.loads(urllib.request.urlopen(req,timeout=90).read())
model=next(iter(f['digests']));opts=f['opts'];seeds=f['seeds'];arms=f['arms'];scenes=f['scenes'];planner=f['planner']
server=subprocess.Popen(['ollama','serve'],env=dict(os.environ,OLLAMA_HOST='127.0.0.1:11459',OLLAMA_NO_CLOUD='1'),stdout=open('ollama.log','w'),stderr=subprocess.STDOUT)
try:
 for _ in range(40):
  if server.poll() is not None:raise RuntimeError('server exit')
  try:
   digests={x['name']:x['digest'] for x in api('tags')['models'] if x['name']==model};break
  except OSError:time.sleep(.5)
 else:raise RuntimeError('server unavailable')
 assert digests==f['digests'] and api('version')==f['runtime']
 plans={}
 for s in scenes:
  for seed in seeds:
   msg=[{'role':'system','content':planner},{'role':'user','content':s['role']+'\n'+'\n'.join(s['history'])+'\n最新要求：'+s['cue']+'\n状態：'+s['note']}]
   t=time.monotonic();r=api('chat',{'model':model,'messages':msg,'options':dict(opts,seed=seed),'stream':False,'keep_alive':'1m'})
   plans[s['id']+':'+str(seed)]=dict(response=r,messages=msg,seconds=time.monotonic()-t)
   save('plans.json',plans)
   print('PLAN',len(plans),flush=True)
 schedule=[(s,a,seed) for s in scenes for a in arms for seed in seeds];random.Random(952).shuffle(schedule);rows=[]
 for s,a,seed in schedule:
  sys=f['common']+'\n'+arms[a]+'\n'+s['role']
  if a!='old':sys+='\n舞台裏の状態メモ：'+s['note']
  if a in ('auto_plan','oracle_plan'):
   plan=plans[s['id']+':'+str(seed)]['response']['message']['content'] if a=='auto_plan' else s['plan']
   sys+='\n舞台裏の行動案：'+plan+'\n行動案を人物の短い台詞にする。案自体を読み上げず、世界状態に矛盾する案は採用しない。'
  msg=[{'role':'system','content':sys}]+[{'role':'user' if i%2==0 else 'assistant','content':v} for i,v in enumerate(s['history'])]+[{'role':'user','content':s['cue']}]
  t=time.monotonic();r=api('chat',{'model':model,'messages':msg,'options':dict(opts,seed=seed),'stream':False,'keep_alive':'1m'})
  rows.append(dict(id=s['id'],arm=a,seed=seed,messages=msg,response=r,seconds=time.monotonic()-t))
  with open('outputs.jsonl','a') as w:w.write(json.dumps(rows[-1],ensure_ascii=False)+'\n')
  print('GEN',len(rows),flush=True)
 assert len(rows)==24 and {x['name']:x['digest'] for x in api('tags')['models'] if x['name']==model}==digests
finally:
 server.terminate()
 try:server.wait(timeout=10)
 except subprocess.TimeoutExpired:server.kill();server.wait()
order=list(range(len(rows)));random.Random(124).shuffle(order)
save('blind.json',[{'blind_id':i,'id':rows[j]['id'],'line':rows[j]['response']['message']['content']} for i,j in enumerate(order)]);save('blind-key.json',order)
