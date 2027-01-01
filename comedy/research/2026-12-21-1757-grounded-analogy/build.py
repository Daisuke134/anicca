import json, hashlib, random, pathlib, statistics
p=pathlib.Path(__file__).parent
scenes=json.loads((p/'scenes.json').read_text())
# Input rows: scene, human setup, AI normal reply, human boke, literal/analogical AI tsukkomi.
rows=[]; blind=[]; key=[]
positions=['A']*4+['B']*4
random.Random(20261221).shuffle(positions)
for i, ((scene,setup,normal,boke,literal,analogy), pos) in enumerate(zip(scenes,positions),1):
    id=f'TC{i:02}'
    history=[{'role':'human','text':setup},{'role':'AI','text':normal},{'role':'human','text':boke}]
    rows.append(dict(id=id,scene=scene,history=history,literal=literal,analogy=analogy,split='dev_authored',human_rating=None,judge_rating=None,audience_laughter=None))
    a,b=(literal,analogy) if pos=='A' else (analogy,literal)
    blind.append(dict(id=id,history=history,A=a,B=b,ratings=None))
    key.append(dict(id=id,literal_position=pos))
assert len(rows)==len(blind)==8
assert len({r[k] for r in rows for k in ('literal','analogy')})==16
assert all(sorted([r['literal'],r['analogy']])==sorted([b['A'],b['B']]) for r,b in zip(rows,blind))
counts={k:[len(r[k]) for r in rows] for k in ('literal','analogy')}
stats=dict(scenarios=len(rows),unique_ai_lines=16,paired_items=8,literal_A=positions.count('A'),literal_B=positions.count('B'),total_chars={k:sum(v) for k,v in counts.items()},mean_chars={k:statistics.mean(v) for k,v in counts.items()},paired_length_diff=[b-a for a,b in zip(counts['literal'],counts['analogy'])],independent_model_calls=0,training_steps=0,human_ratings=0,judge_ratings=0,audience_observations=0)
for name, obj in [('data.json',dict(rows=rows,key=key,stats=stats)),('blind-review.json',blind)]:
    (p/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(stats,ensure_ascii=False)); print('scenes_sha256',hashlib.sha256((p/'scenes.json').read_bytes()).hexdigest())
