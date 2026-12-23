import json,pathlib,collections,hashlib,statistics
p=pathlib.Path(__file__).resolve().parent
def read(n):return [json.loads(x) for x in (p/n).read_text().splitlines()]
rows=read('outputs.jsonl');judge=read('judge.jsonl') if (p/'judge.jsonl').exists() else []
assert len(rows)==48 and len({(r['id'],r['arm']) for r in rows})==48
assert len(judge)==24
counts={}
for arm in ['no_skill','full_v011','compact','compact_example']:
 z=[r for r in rows if r['arm']==arm]
 counts[arm]=dict(n=len(z),mean_seconds=statistics.mean(r['seconds'] for r in z),total_seconds=sum(r['seconds'] for r in z),prompt_tokens=sum(r['usage'].get('prompt_tokens',0) for r in z),completion_tokens=sum(r['usage'].get('completion_tokens',0) for r in z),length_finish=sum(r['finish']=='length' for r in z),exact_silence=sum(r['response'].strip() in ('','SILENCE') for r in z))
b={(r['id'],r['arm']):r['response'] for r in rows}
judge_pairs={}
for j in judge:
 t=j['response'].strip()
 label=j['order'][0] if t=='A' else j['order'][1] if t=='B' else 'tie' if t=='T' else 'invalid'
 judge_pairs.setdefault(j['id'],[]).append(label)
out=dict(counts=counts,compact_example_identical=sum(b[i,'compact']==b[i,'compact_example'] for i in judge_pairs),judge_calls=len(judge),judge_raw=collections.Counter(j['response'].strip() for j in judge),judge_consensus=collections.Counter(v[0] if len(v)==2 and v[0]==v[1] and v[0]!='invalid' else 'invalid_or_order_disagree' for v in judge_pairs.values()),judge_pairs=judge_pairs,judge_note='separate Qwen0.5B checkpoint; blinded labels and both orders; no human calibration; identical outputs require tie to be considered sensible; no humor preference claim')
(p/'metrics.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(out,ensure_ascii=False,indent=2))
