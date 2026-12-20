import json,pathlib
from transformers import AutoTokenizer
p=pathlib.Path(__file__).parent
t=AutoTokenizer.from_pretrained(str(p/'model'),local_files_only=True)
data=json.loads((p/'data.json').read_text())
by={r['id']:r for r in data['train']}
metrics=json.loads((p/'train_metrics.json').read_text())
o={}
for arm,m in metrics.items():
 d={}
 for id in m['order']:
  r=by[id]; pre=t.apply_chat_template(r['messages'],add_generation_prompt=True)
  all_=t.apply_chat_template(r['messages']+[dict(role='assistant',content=r['target'])])
  assert all_[:len(pre)]==pre
  v=d.setdefault(r['role'],dict(updates=0,sequence_tokens=0,target_tokens=0))
  v['updates']+=1;v['sequence_tokens']+=len(all_);v['target_tokens']+=len(all_)-len(pre)
 o[arm]=d
(p/'token-exposure.json').write_text(json.dumps(o,indent=2)+'\n')
print(json.dumps(o))
