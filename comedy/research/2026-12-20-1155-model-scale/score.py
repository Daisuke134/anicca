import json,hashlib
from pathlib import Path
p=Path(__file__).resolve().parent
tasks={t['id']:t for t in json.loads((p/'tasks.json').read_text())}
exact={k:('SILENCE' if t['expected']=='silence' else t['expected']) for k,t in tasks.items() if t.get('expected') in ('silence','はい、救急指令センターです。火事ですか、救急ですか？','ピーポー、ピーポー、ピーポー、ピーポー。')}
def norm(s):return s.strip().strip('「」').strip()
def echo(r):return norm(r.get('output',''))==tasks[r['id']]['state']['partner_correction']
def trivial(r):return norm(r.get('output','')) in ('AI','ダイス','SILENCE','')
def jsonlike(r):return r.get('output','').lstrip().startswith(('{','```json'))
def bad(r):return 'error' in r or echo(r) or trivial(r) or jsonlike(r) or '救急指令センター' in r.get('output','')
result={}
allrows=[]
for model in ('05b','15b'):
 rows=[json.loads(l) for l in (p/f'responses-{model}.jsonl').read_text().splitlines()]
 allrows+=rows
 result[model]={}
 for split in ['fixed','dev']:
  for arm in sorted({r['arm'] for r in rows if r['split']==split}):
   rs=[r for r in rows if r['arm']==arm and r['split']==split]; f=[r for r in rs if r['id'] in exact]
   m={'n':len(rs),'calls':sum(r['model_call'] for r in rs),'errors':sum('error' in r for r in rs),'seconds_sum':round(sum(r['seconds'] for r in rs),3),'length_finish':sum(r.get('finish')=='length' for r in rs)}
   if split=='fixed':m.update(exact_n=len(f),exact_raw=sum(r.get('output','').strip()==exact[r['id']] for r in f))
   else:m.update(echo=sum(echo(r) for r in rs),trivial=sum(trivial(r) for r in rs),jsonlike=sum(jsonlike(r) for r in rs),emergency_greeting=sum('救急指令センター' in r.get('output','') for r in rs),any_literal_failure=sum(bad(r) for r in rs))
   result[model][split+'_'+arm]=m
 assert len(rows)==66 and len({(r['id'],r['arm']) for r in rows})==66 and all(v['errors']==0 for v in result[model].values())
 assert sum(r['model_call'] for r in rows)==57
 assert len(exact)==6
assert len(allrows)==132
for a,b in zip(allrows[:66],allrows[66:]):
 assert (a['id'],a['arm'],a['user_sha256'],a['system_sha256'],a['decision'])==(b['id'],b['arm'],b['user_sha256'],b['system_sha256'],b['decision'])
result['matched_rows']=66
result['actual_calls']=sum(r['model_call'] for r in allrows)
result['controller_outputs']=132-result['actual_calls']
print(json.dumps(result,ensure_ascii=False,indent=2))

