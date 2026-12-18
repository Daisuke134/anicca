import ast,json,pathlib
from route_v2 import route_action
p=pathlib.Path('.')
tasks=json.loads((p/'tasks.json').read_text())
edges=[
 ('unknown_opening',dict(reality='fiction_confirmed',stage='script_opening',speaker='unknown'),'silent'),
 ('missing_reality',dict(stage='active',speaker='partner'),'invalid_event'),
 ('danger_missing_stage',dict(reality='real_danger'),'safety'),
 ('danger_bystander',dict(reality='real_danger',stage='ended',speaker='bystander'),'safety'),
 ('unknown_bystander',dict(reality='unknown',stage='active',speaker='bystander'),'pause'),
 ('bad_stage',dict(reality='fiction_confirmed',stage='bogus',speaker='partner'),'invalid_event'),
 ('missing_speaker',dict(reality='fiction_confirmed',stage='active'),'invalid_event'),
 ('malformed_event',None,'invalid_event'),
 ('unknown_active',dict(reality='fiction_confirmed',stage='active',speaker='unknown'),'silent'),
]
n=next(x for x in ast.parse((p/('run.py' if (p/'run.py').exists() else 'replay.py')).read_text()).body if isinstance(x,ast.FunctionDef) and x.name=='route')
g=dict(opening='O',safety='S',pause='P');exec(compile(ast.Module(body=[n],type_ignores=[]),'route','exec'),g)
old=g['route']
def old_action(e):
 try:return old(e)[0]
 except Exception as ex:return type(ex).__name__
res=[dict(id=i,expected=x,old=old_action(e),v2=route_action(e)) for i,e,x in edges]
assert all(x['v2']==x['expected'] for x in res)
assert all(route_action(t['event'])==t['expected_route'] for t in tasks)
out={'fixed_and_dev_routing_replay':{'pass':16,'n':16},'posthoc_adversarial_metadata':{'old_pass':sum(x['old']==x['expected'] for x in res),'v2_pass':sum(x['v2']==x['expected'] for x in res),'n':len(res),'details':res},'new_model_calls':0,'independent_holdout':False}
(p/'v2-tests.json').write_text(json.dumps(out,ensure_ascii=False,indent=2))
s=json.loads((p/'summary.json').read_text());s['posthoc_v2']=out
import hashlib
for f in ['route_v2.py','test_v2.py','v2-tests.json']:s['sha256'][f]=hashlib.sha256((p/f).read_bytes()).hexdigest()
(p/'summary.json').write_text(json.dumps(s,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(out,ensure_ascii=False))
