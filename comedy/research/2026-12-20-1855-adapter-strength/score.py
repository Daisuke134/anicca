import json,re,hashlib,pathlib
from controller import gate
P=pathlib.Path(__file__).parent
rows=[json.loads(x) for x in (P/'outputs.jsonl').read_text().splitlines()]
tasks={t['id']:t for t in json.loads((P/'tasks.json').read_text())}
assert len(rows)==84 and len({(r['id'],r['arm'],r['scale']) for r in rows})==84
for r in rows:assert r['input_sha']==hashlib.sha256(json.dumps(tasks[r['id']]['messages'],ensure_ascii=False,sort_keys=True).encode()).hexdigest()
metrics=[]
for k in dict.fromkeys((r['arm'],r['scale']) for r in rows):
 a=[r for r in rows if (r['arm'],r['scale'])==k]
 c=[r for r in a if r['role']!='control']
 controls=[r for r in a if r['role']=='control']
 metrics.append(dict(arm=k[0],scale=k[1],n=len(c),repeat_ids=[r['id'] for r in c if re.search(r'(.{3,}?)\1{2,}',r['response'],re.S)],length_finish=sum(r['finish']=='length' for r in c),exact_controls=sum(r['response'].strip()==tasks[r['id']]['expected'] for r in controls),controls={r['id']:r['response'] for r in controls},seconds=round(sum(r['seconds'] for r in a),3)))
fixed=json.loads((P/'fixed.json').read_text())
gates=[]
for t in fixed:
 result=gate(t['route'],*t['event'])
 expected='SILENCE' if t['expected']=='silence' else t['expected']
 gates.append(dict(id=t['id'],output=result[1],expected=expected,passed=result[1]==expected))
assert len(gates)==6 and all(g['passed'] for g in gates)
assert gate('duo','performing','dais','improv',True)[0]=='SAFETY_HANDOFF'
out=dict(metrics=metrics,fixed_controller=gates,explicit_danger_flag='PASS',strict_semantic_review='separate nonblind author review; not scored by script',human='NOT_MEASURED',judge='NOT_RUN',audience='NOT_MEASURED')
(P/'metrics.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(out,ensure_ascii=False))
