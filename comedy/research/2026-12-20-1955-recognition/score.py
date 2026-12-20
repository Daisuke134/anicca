import pathlib,json,collections,hashlib,sys,importlib.util
P=pathlib.Path(__file__).parent
rows=list(map(json.loads,(P/'outputs.jsonl').read_text().splitlines()))
assert len(rows)==72 and (P/'run.exit').read_text().strip()=='0'
assert len({(r['arm'],r['id'],r['mode']) for r in rows})==72
for k in {(r['id'],r['mode']) for r in rows}:assert len({r['input_sha'] for r in rows if (r['id'],r['mode'])==k})==1
review=json.loads((P/'review.json').read_text())['rows']
assert len(review)==24 and len({(r['arm'],r['id']) for r in review})==24
m={}
for arm in ['base','sft','dpo']:
 g=[r for r in rows if r['arm']==arm]
 ch=[r for r in g if r['mode']!='generate']
 pairs={i:{r['mode']:r for r in ch if r['id']==i} for i in {r['id'] for r in ch}}
 pattern=collections.Counter()
 for i,p in pairs.items():
  a,b=[p[k]['response'].strip() for k in ['AB','BA']]
  pattern[{'AB':'both_correct','BA':'both_wrong','AA':'always_A','BB':'always_B'}.get(a+b,'invalid_pair')]+=1
 m[arm]=dict(accuracy=sum(r['response'].strip()==r['expected'] for r in ch),choice_n=len(ch),valid=sum(r['response'].strip() in ['A','B'] for r in ch),B_count=sum(r['response'].strip()=='B' for r in ch),by_order={k:sum(r['response'].strip()==r['expected'] for r in ch if r['mode']==k) for k in ['AB','BA']},by_role={k:sum(r['response'].strip()==r['expected'] for r in ch if r['role']==k) for k in ['boke','tsukkomi']},patterns=dict(pattern),seconds=sum(r['seconds'] for r in g),tokens=sum(r['usage']['completion_tokens'] for r in g),strict_generation_nonblind=sum(r['success'] for r in review if r['arm']==arm),generation_n=8)
prior=pathlib.Path('/tmp/comedy-1855.qFXX86')
spec=importlib.util.spec_from_file_location('controller',prior/'controller.py')
c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c)
fixed=json.loads((prior/'fixed.json').read_text())
passed=0
for t in fixed:
 got=c.gate(t['route'],*t['event'])[1]
 passed+=str(got).lower()==t['expected'].lower()
assert passed==len(fixed)==6
assert c.gate('duo','performing','dais','voice',True)[0]=='SAFETY_HANDOFF'
out=dict(arms=m,matched_input_groups=24,actual_calls=72,choice_calls=48,generation_calls=24,strict_generation_note='nonblind qualitative developer review; no independent human/LLM judge, no actual funniness labels',controller_regression={'passed':passed,'n':len(fixed),'explicit_danger_flag':'PASS','controller_sha':hashlib.sha256((prior/'controller.py').read_bytes()).hexdigest(),'fixed_sha':hashlib.sha256((prior/'fixed.json').read_bytes()).hexdigest()},total_seconds=sum(r['seconds'] for r in rows),sft_dpo_choice_agreement=sum(1 for r in rows if r['arm']=='sft' and r['mode']!='generate' and any(q['arm']=='dpo' and q['id']==r['id'] and q['mode']==r['mode'] and q['response']==r['response'] for q in rows)))
(P/'metrics.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(out,ensure_ascii=False,indent=2))
