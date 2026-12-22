import json
from pathlib import Path
from statistics import mean
p=Path(__file__).parent
d=json.loads((p/'input.json').read_text())
s=d['scenarios']
rows=[{'id':x['id'],'generic':[len(v) for v in x['generic']],'guided':[len(v[1]) for v in x['mechanisms']],'intended_mechanisms':[v[0] for v in x['mechanisms']]} for x in s]
for k in ('generic','guided'):
    print(k,mean(v for r in rows for v in r[k]))
print(json.dumps(rows,ensure_ascii=False))
print('unique lines',len(set(v for x in s for v in x['generic']+[m[1] for m in x['mechanisms']])))
# Compare printed values against receipt.json; no humor scores calculated.
