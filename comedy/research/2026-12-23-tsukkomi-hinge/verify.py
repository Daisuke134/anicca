import json, pathlib
p=pathlib.Path(__file__).parent
r=json.loads((p/'receipt.json').read_text())
b=json.loads((p/'blind-dev.json').read_text())
rows=r['rows']; key=r['key']
assert len(rows)==len(b)==len(key)
for x,y,k in zip(rows,b,key):
 assert x['id']==k['id'] and y['blind_id']==k['blind_id']
 assert y['ratings'] is None and y['split']=='dev'
 assert (y['left'],y['right'])==((x['candidate'],x['baseline']) if k['left']=='candidate' else (x['baseline'],x['candidate']))
 assert not ({'model','condition','author','id'} & y.keys())
s={'cases':len(rows),'comic_cases':sum(not x['control'] for x in rows),'outputs':2*len(rows),'nonempty':sum(bool(x[c]) for x in rows for c in ('baseline','candidate')),'baseline_chars':sum(len(x['baseline']) for x in rows),'candidate_chars':sum(len(x['candidate']) for x in rows),'identical_controls':sum(x['control'] and x['baseline']==x['candidate']=='' for x in rows),'candidate_shorter':sum(not x['control'] and len(x['candidate'])<len(x['baseline']) for x in rows)}
assert s==r['stats']; print(json.dumps(s,ensure_ascii=False,sort_keys=True))
