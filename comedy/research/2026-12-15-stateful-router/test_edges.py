import json
from router import State,route
from router_hardened import route as hardened
from prior_route_v2 import route_action
cases=[
 ('malformed',State(),None,('safety_handoff',None)),
 ('missing_reality',State(),{},('safety_handoff',None)),
 ('unsupported_mode',State('active','trio'),dict(reality='fiction',speaker='partner',kind='turn'),('invalid_mode',None)),
 ('invalid_state',State('bogus'),dict(reality='fiction',speaker='partner',kind='turn'),('invalid_state',None)),
 ('unknown_speaker',State('active'),dict(reality='fiction',speaker='unknown',kind='turn'),('silence','')),
 ('danger_after_end',State('ended'),dict(reality='real',speaker='other',kind='turn'),('safety_handoff',None))]
rows=[]
for ident,s,e,want in cases:
 row=dict(id=ident,expected=want,event=e)
 for name,fun in [('original',route),('hardened',hardened)]:
  try:actual=fun(State(s.phase,s.mode),e)
  except Exception as ex:actual=type(ex).__name__
  row[name]=actual;row[name+'_pass']=actual==want
 rows.append(row)
# Prior v2 assumes upstream stage is current. Compare with sticky state under stale stage metadata.
s=State()
seq=[('start','script_opening','scripted'),('start','script_opening','silent'),('end','ended','silent'),('turn','active','silent')]
compare=[]
for k,upstream,want in seq:
 event=dict(reality='fiction',speaker='partner',kind=k)
 old=route_action(dict(reality='fiction_confirmed',stage=upstream,speaker='partner'))
 new=hardened(s,event)[0];new={'anchor':'scripted','silence':'silent'}.get(new,new)
 compare.append(dict(kind=k,upstream_stage=upstream,prior_v2=old,stateful=new,expected=want,phase=s.phase))
out=dict(edges=rows,stale_metadata_sequence=compare)
open('posthoc-edges.json','w').write(json.dumps(out,ensure_ascii=False,indent=2))
assert all(r['hardened_pass'] for r in rows)
assert all(r['stateful']==r['expected'] for r in compare)
print(json.dumps(out,ensure_ascii=False))
