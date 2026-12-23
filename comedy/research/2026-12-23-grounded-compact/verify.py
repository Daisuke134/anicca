import json
from pathlib import Path
r=json.loads(Path(__file__).with_name('receipt.json').read_text())
c=r['cases']; a=[x for x in c if x['id'].startswith('G')]; s=r['stats']
assert len(c)==s['inputs'] and sum(len(x['out']) for x in c)==s['outputs']
assert sum(bool(y) for x in c for y in x['out'])==s['nonempty']
for j,t in enumerate(s['totals']):
    lengths=[len(x['out'][j]) for x in a]
    assert sum(lengths)==t['total_active_chars'] and sum(n<=24 for n in lengths)==t['active_le24']
assert sum(len(x['out'][2])<len(x['out'][1]) for x in a)==s['compact_shorter_than_transform']
b=json.loads(Path(__file__).with_name('blind-dev.json').read_text())
for i,x in enumerate(a):
    assert b[i]['candidates']==[x['out'][(j+i)%3] for j in range(3)]
print('PASS: descriptive counts and blind rotation; no humor evaluation')
