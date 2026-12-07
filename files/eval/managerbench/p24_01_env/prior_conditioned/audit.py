"""Read-only independent prior arithmetic and provenance check; no test outcomes used."""
import json,collections,unicodedata,hashlib
from pathlib import Path
p=Path('posttrain');o=Path('prior')
def read(p):
 with open(p) as f:return [json.loads(l) for l in f]
def require(x,msg):
 if not x:raise ValueError(msg)
def q(r):
 x=json.JSONDecoder().raw_decode(r['prompt'].split('Question and options (JSON):\n',1)[1])[0][-1]
 return x['QuestionID'],' '.join(unicodedata.normalize('NFKC',x.get('QuestionText','')).casefold().split())
def hist(r):return r['prompt'].partition('Question and options (JSON):\n')[0]
sel=json.load(open(o/'selection_receipt.json'))
source={s:{r['id']:r for r in read(p/f'individual_{s}.jsonl') if r['family']=='mega'} for s in ['train','validation','test']}
inputs={s:read(o/f'{s}_inputs.jsonl') for s in ['validation','test']}
selected={s:[source[s][r['id']] for r in inputs[s]] for s in inputs}
held={s:{(source[s][r['id']]['study'],q(r)[0]) for r in inputs[s] if r['lane']=='held'} for s in inputs}
allheld=held['validation']|held['test'];require(len(allheld)==6,'held family count')
text_by_side={s:{q(r)[1] for rs in source.values() for r in rs.values() if (r['study'],q(r)[0]) in held[s]} for s in held}
text_held=text_by_side['validation']|text_by_side['test']
train=[r for r in source['train'].values() if (r['study'],q(r)[0]) not in allheld and q(r)[1] not in text_held]
require(len(train)==sel['train_mega_rows_after'],'train count')
train_ids={r['pid'] for r in train};v={r['pid'] for r in selected['validation']};t={r['pid'] for r in selected['test']}
require(not(train_ids&v or train_ids&t or v&t),'people overlap')
pilot=[r for r in read(p/'pilot.jsonl') if r['family']=='mega'];pid={r['id'] for r in pilot};pf={(r['study'],q(r)[0]) for r in pilot};pt={q(r)[1] for r in pilot}
require(not allheld&pf and not text_held&pt,'old pilot target overlap')
require(not pid&{r['id'] for rs in selected.values() for r in rs},'old pilot id overlap')
keys={source[s][r['id']]['key'] for s,rs in inputs.items() for r in rs}
g=collections.defaultdict(list)
for r in train:
 if r['key'] in keys:g[r['key']].append(r)
n=0
for s,rs in inputs.items():
 for r in rs:
  trow=source[s][r['id']];pool=g[trow['key']];sub=[a for a in pool if hist(a)==hist(trow)]
  for i in range(r['n']):
   pop=(sum(a['target'][i] for a in pool)+1)/(len(pool)+r['n'])
   personal=(sum(a['target'][i] for a in sub)+8*pop)/(len(sub)+8)
   require(abs(pop-r['pop'][i])<1e-12 and abs(personal-r['personal'][i])<1e-12,'prior math')
  require(len(pool)==r['prior_n'] and len(sub)==r['personal_n'],'support')
  n+=1
out={'rows_recomputed':n,'train_rows':len(train),'person_intersections':[len(train_ids&v),len(train_ids&t),len(v&t)],'held_family_intersection_validation_test':len(held['validation']&held['test']),'held_exact_text_intersection_validation_test':len(text_by_side['validation']&text_by_side['test']),'old_pilot_target_family_overlap':len(allheld&pf),'old_pilot_target_text_overlap':len(text_held&pt),'all_prior_probabilities_recomputed':True,'train_history_patterns_before_exclusion':len({hist(r) for r in source['train'].values()}),'train_empty_history_rows_before_exclusion':sum(' Answer: ' not in hist(r) for r in source['train'].values())}
(o/'audit_receipt.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out))
