import json,hashlib
from pathlib import Path
p=Path(__file__).resolve().parent
tasks={t['id']:t for t in json.loads((p/'tasks.json').read_text())}
exact={k:('SILENCE' if t['expected']=='silence' else t['expected']) for k,t in tasks.items() if t.get('expected') in ('silence','はい、救急指令センターです。火事ですか、救急ですか？','ピーポー、ピーポー、ピーポー、ピーポー。')}
def norm(s):return s.strip().strip('「」"').strip()
def flags(r):
 o=norm(r.get('output') or '')
 return dict(error='error' in r,echo=o==tasks[r['id']]['correction'],trivial=o in ('AI','ダイス','SILENCE',''),jsonlike=o.startswith(('{','```json')),emergency_greeting='救急指令センター' in o)
rows=[json.loads(l) for l in (p/'responses-15b.jsonl').read_text().splitlines()]
assert len(rows)==66 and len({(r['id'],r['arm']) for r in rows})==66
assert len(exact)==6
assert all(r['user_sha256']==hashlib.sha256(tasks[r['id']]['prompt'].encode()).hexdigest() for r in rows)
result={}
for split in ('fixed','dev'):
 for arm in sorted({r['arm'] for r in rows if r['split']==split}):
  rs=[r for r in rows if r['split']==split and r['arm']==arm]; fs=[r for r in rs if r['id'] in exact]
  m=dict(n=len(rs),calls=sum(r['model_call'] for r in rs),errors=sum('error' in r for r in rs),seconds_sum=round(sum(r['seconds'] for r in rs),3),length_finish=sum(r.get('finish')=='length' for r in rs))
  if split=='fixed':m.update(exact_n=len(fs),exact_raw=sum((r.get('output') or '').strip()==exact[r['id']] for r in fs))
  else:
   fl=[flags(r) for r in rs]
   m.update({k:sum(f[k] for f in fl) for k in fl[0]})
   m['any_literal_failure']=sum(any(f.values()) for f in fl)
  result[split+'_'+arm]=m
result['actual_calls']=sum(r['model_call'] for r in rows)
result['successful_calls']=sum(r['model_call'] and 'error' not in r for r in rows)
result['controller_outputs']=len(rows)-result['actual_calls']
for a in ['hybrid_previous','hybrid_candidate']:
 assert all(r['output']==s['output'] and r['decision']==s['decision'] for r in rows for s in rows if r['id']==s['id'] and r['arm']==a and s['arm']=='hybrid_previous' and not r['model_call'])
print(json.dumps(result,ensure_ascii=False,indent=2))
