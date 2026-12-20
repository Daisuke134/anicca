import json
from stage_controller import gate
from pathlib import Path
tasks=json.loads(Path('fixed.json').read_text())
results=[]
for row in tasks:
 phase,speaker,event=row['event']
 action,line,new_phase=gate(row['route'],phase,speaker,event)
 expected=row['expected']
 exact=expected=='silence' or expected in ['はい、救急指令センターです。火事ですか、救急ですか？','ピーポー、ピーポー、ピーポー、ピーポー。']
 results.append(dict(id=row['id'],action=action,exact=exact,pass_exact=(line==('SILENCE' if expected=='silence' else expected)) if exact else None))
assert sum(r['exact'] for r in results)==6
assert all(r['pass_exact'] for r in results if r['exact'])
assert gate('duo','ended','dais','improv',True)[0]=='SAFETY_HANDOFF'
out=dict(results=results,known_exact='6/6',danger_flag='PASS',scope='unchanged controller with trusted events; same route for all candidate arms; free creative fixed cases NOT_RUN; no speech or emergency recognition')
Path('fixed-result.json').write_text(json.dumps(out,ensure_ascii=False,indent=2))
print(out)
