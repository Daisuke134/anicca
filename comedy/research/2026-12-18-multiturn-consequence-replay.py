"""Run on a local Ollama endpoint at 127.0.0.1:11459 with exact model digest; no publish. Usage: python replay.py frozen-dev.json NEW_OUTPUT_DIRECTORY. Fresh samples can differ by runtime/hardware. No model downloading or auto-start."""
import pathlib as P,json,random,time,urllib.request,sys
f=json.loads(P.Path(sys.argv[1]).read_text());p=P.Path(sys.argv[2]);p.mkdir()
import os
os.chdir(p);p=P.Path('.')
def save(k,v):p.joinpath(k).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def api(k,data=None):
 req=urllib.request.Request('http://127.0.0.1:11459/api/'+k,data=json.dumps(data).encode() if data is not None else None,headers={'Content-Type':'application/json'})
 return json.loads(urllib.request.urlopen(req,timeout=90).read())
model=next(iter(f['digests']));digests=f['digests'];assert {x['name']:x['digest'] for x in api('tags')['models'] if x['name']==model}==digests
assert api('version')==f['runtime']
scenes=f['scenes'];arms=f['arms'];seeds=f['seeds'];opts=f['opts']
schedule=[(s,a,seed) for s in scenes for a in arms for seed in seeds];random.Random(193).shuffle(schedule)
rows=[]
for s,a,seed in schedule:
 msg=[{'role':'system','content':f['common']+'\n'+arms[a]+'\n'+s['role']},{'role':'user','content':s['history'][0]},{'role':'assistant','content':s['history'][1]}]
 beats=[]
 for turn,cue in enumerate(s['cues']):
  msg.append({'role':'user','content':cue});t=time.monotonic();r=api('chat',{'model':model,'messages':msg,'options':dict(opts,seed=seed+turn*100),'stream':False,'keep_alive':'1m'});dt=time.monotonic()-t
  beats.append(dict(messages=list(msg),response=r,seconds=dt,seed=seed+turn*100));msg.append({'role':'assistant','content':r['message']['content']})
 row=dict(id=s['id'],arm=a,seed=seed,beats=beats);rows.append(row)
 with open('outputs.jsonl','a') as w:w.write(json.dumps(row,ensure_ascii=False)+'\n')
 print('CHAIN',len(rows),flush=True)
assert len(rows)==18 and {x['name']:x['digest'] for x in api('tags')['models'] if x['name']==model}==digests
order=list(range(len(rows)));random.Random(878).shuffle(order)
save('blind.json',[{'blind_id':i,'scene':next(s for s in scenes if s['id']==rows[j]['id']),'lines':[b['response']['message']['content'] for b in rows[j]['beats']]} for i,j in enumerate(order)]);save('blind-key.json',order)
