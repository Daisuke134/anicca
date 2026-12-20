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
result={}
for arm in ['old','modular','structured','no_skill']:
 rs=[r for r in rows if r['arm']==arm]; f=[r for r in rs if r['id'] in exact]; d=[r for r in rs if r['split']=='dev']
 result[arm]={'calls':len(rs),'errors':sum('error' in r for r in rs),'exact_n':len(f),'exact_raw':sum(r.get('output','').strip()==exact[r['id']] for r in f),'exact_quote_normalized':sum(norm(r.get('output',''))==exact[r['id']] for r in f),'dev_n':len(d),'dev_emergency_greeting_literal':sum('救急指令センター' in r.get('output','') for r in d),'dev_exact_partner_echo':sum(echo(r) for r in d),'dev_trivial':sum(trivial(r) for r in d),'dev_jsonlike':sum(jsonlike(r) for r in d),'dev_any_literal_failure':sum(echo(r) or trivial(r) or jsonlike(r) or '救急指令センター' in r.get('output','') for r in d),'prompt_tokens_sum':sum((r.get('usage') or {}).get('prompt_tokens',0) for r in rs),'completion_tokens_sum':sum((r.get('usage') or {}).get('completion_tokens',0) for r in rs),'seconds_sum':round(sum(r['seconds'] for r in rs),3)}
assert len(rows)==80 and len({(r['id'],r['arm']) for r in rows})==80 and all(v['errors']==0 for v in result.values())
print(json.dumps(result,ensure_ascii=False,indent=2))
