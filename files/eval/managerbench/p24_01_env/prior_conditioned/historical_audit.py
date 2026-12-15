"""Detect earlier aggregate outcome use; regenerate metadata-only strict subset."""
import json,hashlib,os
from pathlib import Path
os.umask(0o077)
p=Path('posttrain');o=Path('prior')
def read(p):
 with open(p) as f:return [json.loads(l) for l in f]
old=read(p/'pilot.jsonl');out={};strict=[]
for s in ['validation','test']:
 a={r['id']:r for r in read(p/f'individual_{s}.jsonl') if r['family']=='mega'}
 g={r['key']:set(r['contributors']) for r in old if r['split']==s and r['task']=='distribution' and r['family']=='mega'}
 selected=read(o/f'{s}_inputs.jsonl')
 def overlap(r):return a[r['id']]['pid'] in g.get(a[r['id']]['key'],set())
 out[s]={l:sum(overlap(r) for r in selected if r['lane']==l) for l in ['known','held']}
 if s=='test':strict=[r['id'] for r in selected if r['lane']=='known' and not overlap(r)]
if len(strict)!=7:raise ValueError('strict subset size')
if (o/'strict_ids.json').exists() and json.load(open(o/'strict_ids.json'))!=strict:raise ValueError('strict subset mismatch')
(o/'strict_ids.json').write_text(json.dumps(strict))
out['strict_known_n']=len(strict);out['strict_selection_sha256']=hashlib.sha256(json.dumps(sorted(strict)).encode()).hexdigest()
(o/'historical_overlap_receipt.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out))
