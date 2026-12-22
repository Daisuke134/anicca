"""Local-only replay; python3 replay.py LOCAL_FREEZE_JSON NEW_OUTPUT_DIRECTORY. Existing local Ollama port 11459; no model download, publication, or external data. Does not reproduce human/judge labels or stage router."""
import pathlib as P,json,random,time,urllib.request,sys,os
f=json.loads(P.Path(sys.argv[1]).read_text());p=P.Path(sys.argv[2]);p.mkdir();os.chdir(p);p=P.Path('.')
def save(k,v):p.joinpath(k).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def api(k,data=None):
 req=urllib.request.Request('http://127.0.0.1:11459/api/'+k,data=json.dumps(data).encode() if data is not None else None,headers={'Content-Type':'application/json'})
 return json.loads(urllib.request.urlopen(req,timeout=90).read())
model=next(iter(f['digests']));digests=f['digests'];assert {x['name']:x['digest'] for x in api('tags')['models'] if x['name']==model}==digests
assert api('version')==f['runtime']
scenes=f['scenes'];arms=f['arms'];seeds=f['seeds'];opts=f['opts'];extract=f['extract']
notes={}
for s in scenes:
 numbered='\n'.join(f'{i+1}: {"ダイス" if i%2==0 else "AI"}「{v}」' for i,v in enumerate(s['history']))+'\n5: ダイス「'+s['cue']+'」'
 notes[s['id']]={}
 for mode in ('baseline','candidate'):
  prompt=extract if mode=='baseline' else f['extract_candidate']
  user=s['role']+'\n'+numbered
  if mode=='candidate':user+='\n根拠候補（過去のAI発話のみ）：\n2: '+s['history'][1]+'\n4: '+s['history'][3]+'\n0: 根拠なし'
  t=time.monotonic();r=api('chat',{'model':model,'messages':[{'role':'system','content':prompt},{'role':'user','content':user}],'format':'json' if mode=='baseline' else f['schema'],'options':dict(opts,temperature=0,seed=42,num_predict=150),'stream':False,'keep_alive':'1m'})
  try:
   j=json.loads(r['message']['content']);i=j['evidence_turn'];valid=type(i)==int and i in (2,4) and isinstance(j['pending'],str) and bool(j['pending'].strip())
   if mode=='baseline':valid=valid and j['quote']==s['history'][i-1]
   else:valid=valid and j['status'] in ('pending','resolved')
  except (ValueError,KeyError,TypeError):j={};valid=False
  note=('根拠発話：'+s['history'][i-1]+'。状態：'+j.get('status','unknown')+'。未解決事項：'+j['pending']) if valid else ''
  notes[s['id']][mode]=dict(parsed=j,valid=valid,note=note,response=r,seconds=time.monotonic()-t)
save('extractions.json',notes)
schedule=[(s,a,seed) for s in scenes for a in arms for seed in seeds];random.Random(238).shuffle(schedule)
rows=[]
for s,a,seed in schedule:
 sys=f['common']+'\n'+arms[a]+'\n'+s['role']
 note={'oracle':s['note'],'baseline_auto':notes[s['id']]['baseline']['note'],'candidate_auto':notes[s['id']]['candidate']['note']}.get(a,'')
 if note:sys+='\n舞台裏の状態メモ：'+note
 msg=[{'role':'system','content':sys}]+[{'role':'user' if i%2==0 else 'assistant','content':v} for i,v in enumerate(s['history'])]+[{'role':'user','content':s['cue']}]
 t=time.monotonic();r=api('chat',{'model':model,'messages':msg,'options':dict(opts,seed=seed),'stream':False,'keep_alive':'1m'});dt=time.monotonic()-t
 rows.append(dict(id=s['id'],arm=a,seed=seed,messages=msg,response=r,seconds=dt))
 with open('outputs.jsonl','a') as w:w.write(json.dumps(rows[-1],ensure_ascii=False)+'\n')
 print('GEN',len(rows),flush=True)
assert len(rows)==40 and {x['name']:x['digest'] for x in api('tags')['models'] if x['name']==model}==digests
order=list(range(len(rows)));random.Random(883).shuffle(order)
save('blind.json',[{'blind_id':i,'id':rows[j]['id'],'line':rows[j]['response']['message']['content']} for i,j in enumerate(order)]);save('blind-key.json',order)
