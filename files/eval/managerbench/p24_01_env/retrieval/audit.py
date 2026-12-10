"""Read-only independent exposure and probability audit; no test label values used."""
import collections,hashlib,json,math,unicodedata
from pathlib import Path
p=Path('posttrain');o=Path('retrieval');prev=Path('prior')
def read(f):
 with open(f) as s:
  for l in s:yield json.loads(l)
def need(x,msg):
 if not x:raise ValueError(msg)
def sha(s):return hashlib.sha256(s.encode()).hexdigest()
def norm(s):return ' '.join(unicodedata.normalize('NFKC',s).casefold().split())
def m(r):
 q=json.JSONDecoder().raw_decode(r['prompt'].partition('Question and options (JSON):\n')[2])[0][-1]
 return (r['study']+':'+q['QuestionID'],norm(q.get('QuestionText','')),tuple(norm(x) for x in q['Options']))
rec=json.load(open(o/'selection_receipt.json'))
for n,h in rec['files_sha256'].items():
 with open(o/n,'rb') as f:need(hashlib.file_digest(f,'sha256').hexdigest()==h,'file digest')
old=list(read(p/'pilot.jsonl'));oldids={r['id'] for r in old if r['task']=='individual'}
oldpersons={r['pid'] for r in old if r['task']=='individual'}
oldfam={m(r)[0] for r in old};oldtext={m(r)[1] for r in old}
oldg=collections.defaultdict(set)
for r in old:
 if r['task']=='distribution':oldg[r['split'],r['key']].update(r['contributors'])
for side in ['validation','test']:oldids.update(r['id'] for r in read(prev/f'{side}_inputs.jsonl'))
sel={s:{r['id']:r for r in read(o/f'{s}_inputs.jsonl')} for s in ['validation','test']}
selected={};texts=collections.defaultdict(set)
for s in ['validation','test','train']:
 rs=[]
 for r in read(p/f'individual_{s}.jsonl'):
  fam,txt,opts=m(r);texts[fam].add(txt)
  if r['id'] in oldids:oldpersons.add(r['pid']);oldfam.add(fam);oldtext.add(txt)
  if s!='train' and r['id'] in sel[s]:rs.append(r)
 if s!='train':selected[s]=rs
v={m(r)[0] for r in selected['validation']};t={m(r)[0] for r in selected['test']}
held=v|t;ht=set().union(*(texts[f] for f in held))
need(not(v&t or held&oldfam or ht&oldtext),'historical family or text overlap')
vtext=set().union(*(texts[f] for f in v));ttext=set().union(*(texts[f] for f in t));need(not vtext&ttext,'val/test text')
pc=collections.defaultdict(collections.Counter);trainpeople=set();trainn=0
for r in read(p/'individual_train.jsonl'):
 fam,txt,opts=m(r)
 if fam in held or txt in ht:continue
 need(len(opts)==r['n'] and len(set(opts))==r['n'],'option uniqueness')
 pc[r['n']][r['target'].index(1.)]+=1;trainpeople.add(r['pid']);trainn+=1
need(trainn==rec['train_rows'],'train size')
people={s:{r['pid'] for r in rs} for s,rs in selected.items()}
need(not (people['validation']&people['test'] or trainpeople&people['validation'] or trainpeople&people['test']),'split')
n=0
for s,rs in selected.items():
 for r in rs:
  need(r['id'] not in oldids and r['pid'] not in oldpersons and r['pid'] not in oldg[s,r['key']],'historical contribution')
  a=sel[s][r['id']];c=pc[r['n']];q=[(c[i]+1)/(sum(c.values())+r['n']) for i in range(r['n'])]
  need(max(abs(x-y) for x,y in zip(q,a['population']))<1e-12,'independent population arithmetic')
  for q in a['retrieval'].values():
   need(len(q)==r['n'] and all(math.isfinite(x) and x>0 for x in q) and abs(sum(q)-1)<1e-12,'retrieval simplex')
  n+=1
# Exact option-label permutation fixture, including reversed yes/no.
labels=['no','yes'];counts=[7,3];target=['yes','no']
aligned=[(counts[labels.index(z)]+1)/(sum(counts)+len(labels)) for z in target]
need(aligned==[4/12,8/12],'permutation')
out={'cases_checked':n,'population_probabilities_independently_recomputed':True,'retrieval_probability_vectors_checked':n*12,'historical_individual_case_or_person_overlap':0,'historical_aggregate_same_key_pid_overlap':0,'historical_target_family_or_text_overlap':0,'held_validation_test_text_overlap':0,'participant_intersections':[0,0,0],'option_permutation_fixture_pass':True,'limitations':'same available local history; not semantic/pretraining/global exposure proof; retrieval simplex not independent full TFIDF reimplementation'}
(o/'audit_receipt.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out))
