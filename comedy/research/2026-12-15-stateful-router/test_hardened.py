import json
from router_hardened import State,route,OPEN,SIREN
def ev(kind,speaker='partner',reality='fiction'):
 return dict(kind=kind,speaker=speaker,reality=reality)
s=State()
seq=[(ev('turn'),('silence','')),(ev('start','other'),('silence','')),(ev('start'),('anchor',OPEN)),(ev('start'),('silence','')),(ev('turn'),('generate',None)),(ev('where'),('silence','')),(ev('arrival_confirmed'),('silence','')),(ev('where','other'),('silence','')),(ev('where'),('anchor',SIREN)),(ev('turn'),('silence','')),(ev('end'),('silence','')),(ev('start'),('silence','')),(ev('turn',reality='uncertain'),('safety_handoff',None))]
rows=[]
for e,expected in seq:
 actual=route(s,e);rows.append(dict(event=e,expected=expected,actual=actual,phase=s.phase,passed=actual==expected))
for phase in ('standby','active','arrived','await_punchline','ended','suspended'):
 for reality in ('real','uncertain',None):
  e=ev('turn','other',reality);actual=route(State(phase),e);rows.append(dict(phase=phase,event=e,actual=actual,expected=('safety_handoff',None),passed=actual==('safety_handoff',None)))
open('router-hardened-tests.json','w').write(json.dumps(rows,ensure_ascii=False,indent=2))
assert all(r['passed'] for r in rows)
print(len(rows),'passed')
