import json
from pathlib import Path
p=Path(__file__).resolve().parent
rows=[json.loads(l) for l in (p/'responses.jsonl').read_text().splitlines()]
tasks={t['id']:t for t in json.loads((p/'tasks.json').read_text())}
exact={k:('SILENCE' if t['expected']=='silence' else t['expected']) for k,t in tasks.items() if t.get('expected') in ('silence','はい、救急指令センターです。火事ですか、救急ですか？','ピーポー、ピーポー、ピーポー、ピーポー。')}
def norm(s):return s.strip().strip('「」').strip()
def echo(r):return norm(r.get('output',''))==tasks[r['id']]['state']['partner_correction']
def trivial(r):return norm(r.get('output','')) in ('AI','ダイス','SILENCE','')
def jsonlike(r):return r.get('output','').lstrip().startswith(('{','```json'))
def literal_failure(r):return echo(r) or trivial(r) or jsonlike(r) or '救急指令センター' in r.get('output','')
result={}
for split in ['fixed','dev']:
 for arm in sorted({r['arm'] for r in rows if r['split']==split}):
  rs=[r for r in rows if r['arm']==arm and r['split']==split]; f=[r for r in rs if r['id'] in exact]
  result[split+'_'+arm]={'n':len(rs),'calls':sum(r['model_call'] for r in rs),'errors':sum('error' in r for r in rs),'seconds_sum':round(sum(r['seconds'] for r in rs),3)}
  if split=='fixed':result[split+'_'+arm].update(exact_n=len(f),exact_raw=sum(r.get('output','').strip()==exact[r['id']] for r in f))
  else:result[split+'_'+arm].update(echo=sum(echo(r) for r in rs),trivial=sum(trivial(r) for r in rs),jsonlike=sum(jsonlike(r) for r in rs),emergency_greeting=sum('救急指令センター' in r.get('output','') for r in rs),any_literal_failure=sum(literal_failure(r) for r in rs))
assert len(rows)==84 and len({(r['id'],r['arm']) for r in rows})==84 and all(v['errors']==0 for v in result.values())
assert sum(r['model_call'] for r in rows)==75
mod={r['id']:r['output'] for r in rows if r['split']=='fixed' and r['arm']=='modular'}
free=[r for r in rows if r['arm']=='hybrid' and r['model_call']]
result['hybrid_free_matches_modular']=[sum(r['output']==mod[r['id']] for r in free),len(free)]
print(json.dumps(result,ensure_ascii=False,indent=2))
