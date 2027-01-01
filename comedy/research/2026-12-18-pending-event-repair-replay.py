"""Offline replay on existing local Ollama at 127.0.0.1:11459. Usage: python3 replay.py LOCAL_FROZEN_DEV_JSON NEW_OUTPUT_DIRECTORY. No model download/start or publication. Local exact input JSON retained separately; generation can differ by runtime/hardware."""
import pathlib as P,json,random,time,urllib.request,sys,os
f=json.loads(P.Path(sys.argv[1]).read_text());p=P.Path(sys.argv[2]);p.mkdir();os.chdir(p);p=P.Path('.')
def save(k,v):p.joinpath(k).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def api(k,data=None):
 req=urllib.request.Request('http://127.0.0.1:11459/api/'+k,data=json.dumps(data).encode() if data is not None else None,headers={'Content-Type':'application/json'})
 return json.loads(urllib.request.urlopen(req,timeout=90).read())
model=next(iter(f['digests']));digests=f['digests'];assert {x['name']:x['digest'] for x in api('tags')['models'] if x['name']==model}==digests
assert api('version')==f['runtime']
scenes=f['scenes'];arms=f['arms'];seeds=f['seeds'];opts=f['opts']
schedule=[(s,a,seed) for s in scenes for a in arms for seed in seeds];random.Random(194).shuffle(schedule)
rows=[]
for s,a,seed in schedule:
 sys=f['common']+'\n'+arms[a]+'\n'+s['role']
 if a=='pending':sys+='\n舞台裏の状態メモ：'+s['note']
 msg=[{'role':'system','content':sys}]+[{'role':'user' if i%2==0 else 'assistant','content':v} for i,v in enumerate(s['history'])]+[{'role':'user','content':s['cue']}]
 t=time.monotonic();r=api('chat',{'model':model,'messages':msg,'options':dict(opts,seed=seed),'stream':False,'keep_alive':'1m'});dt=time.monotonic()-t
 row=dict(id=s['id'],arm=a,seed=seed,messages=msg,response=r,seconds=dt);rows.append(row)
 with open('outputs.jsonl','a') as w:w.write(json.dumps(row,ensure_ascii=False)+'\n')
 print('GEN',len(rows),flush=True)
assert len(rows)==24 and {x['name']:x['digest'] for x in api('tags')['models'] if x['name']==model}==digests
order=list(range(len(rows)));random.Random(879).shuffle(order)
save('blind.json',[{'blind_id':i,'scene':next({k:v for k,v in s.items() if k!='note'} for s in scenes if s['id']==rows[j]['id']),'line':rows[j]['response']['message']['content']} for i,j in enumerate(order)]);save('blind-key.json',order)
