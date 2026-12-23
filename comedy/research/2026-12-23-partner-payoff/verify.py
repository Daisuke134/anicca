import json,pathlib
p=pathlib.Path(__file__).resolve().parent
r=json.loads((p/'receipt.json').read_text())
for k in ('baseline','candidate'):
 c=r['cases']; s={'episodes':len(c),'ai_turns':2*len(c),'human_simulated_turns':2*len(c),'ai_chars':sum(len(x[k][i][3:]) for x in c for i in (0,2)),'human_chars':sum(len(x[k][i][3:]) for x in c for i in (1,3))}
 assert s==r['stats'][k], (s,r['stats'][k]); print(k,s)
b=json.loads((p/'blind-dev.json').read_text()); assert len(b)==len(r['cases'])
for i,(a,x) in enumerate(zip(b,r['cases'])):
 assert a['prefix']==x['prefix'] and a['left']==x['candidate' if i%2 else 'baseline'] and a['right']==x['baseline' if i%2 else 'candidate']; assert all(v is None for v in a['ratings'].values())
assert all(x['baseline']==x['candidate'] for x in r['controls']); print('PASS descriptive counts and panel consistency; no quality assessment')
