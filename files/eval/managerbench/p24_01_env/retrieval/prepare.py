"""Frozen question-family selection and train-only lexical retrieval index. Private outputs only."""
import os,json,hashlib,collections,unicodedata
from pathlib import Path
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import FeatureUnion
from sklearn.metrics.pairwise import cosine_similarity
os.umask(0o077)
p=Path('posttrain');o=Path('retrieval');prev=Path('prior')
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(s):return hashlib.sha256(s.encode()).hexdigest()
def fh(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def rows(p):
 with open(p) as f:
  for l in f:yield json.loads(l)
def write(p,rs):
 with open(p,'w') as f:
  for r in rs:f.write(json.dumps(r,ensure_ascii=False,separators=(',',':'),allow_nan=False)+'\n')
def norm(s):return ' '.join(unicodedata.normalize('NFKC',s).casefold().split())
def meta(r):
 t=json.JSONDecoder().raw_decode(r['prompt'].split('Question and options (JSON):\n',1)[1])[0]
 q=t[-1];opts=q.get('Options',[])
 if not isinstance(opts,list) or not all(isinstance(x,str) for x in opts) or len(opts)!=r['n']:return None
 labels=tuple(norm(x) for x in opts)
 if not all(labels) or len(set(labels))!=len(labels):return None
 return (r['study']+':'+q['QuestionID'],norm(q.get('QuestionText','')),labels,' '.join(str(x.get('QuestionText','')) for x in t))
def order(s):return sha('retrieval-20261208:'+s)
br=json.load(open(p/'build_receipt.json'));ps=json.load(open(prev/'selection_receipt.json'))
for n in ['individual_train.jsonl','individual_validation.jsonl','individual_test.jsonl','pilot.jsonl']:
 need(fh(p/n)==br['files_sha256'][n],'source digest')
for s in ['validation','test']:
 n=s+'_inputs.jsonl';need(fh(prev/n)==ps['files_sha256'][n],'prior input digest')
oldpilot=list(rows(p/'pilot.jsonl'))
oldids={r['id'] for r in oldpilot if r['task']=='individual'}
oldpids={r['pid'] for r in oldpilot if r['task']=='individual'}
oldgroups=collections.defaultdict(set);oldfam=set();oldtxt=set()
for r in oldpilot:
 m=meta(r)
 if m:oldfam.add(m[0]);oldtxt.add(m[1])
 if r['task']=='distribution':oldgroups[r['split'],r['key']].update(r['contributors'])
for side in ['validation','test']:
 oldids.update(r['id'] for r in rows(prev/f'{side}_inputs.jsonl'))
allrows={};famtext=collections.defaultdict(set);firstids=set();invalid=collections.Counter()
for side in ['train','validation','test']:
 a=[];count=collections.Counter()
 for r in rows(p/f'individual_{side}.jsonl'):
  count[r['study']]+=1
  m=meta(r)
  if not m:invalid[side]+=1;continue
  r['_m']=m
  famtext[m[0]].add(m[1])
  if r['id'] in oldids:
   oldpids.add(r['pid']);oldfam.add(m[0]);oldtxt.add(m[1])
  if count[r['study']]<=32:firstids.add(r['id'])
  if count[r['study']]==1 and side=='test':oldfam.add(m[0]);oldtxt.add(m[1]);oldpids.add(r['pid'])
  a.append(r)
 allrows[side]=a
# Historical question and participant exclusions at metadata level, not target outcomes.
eligible={};counts={}
for side in ['validation','test']:
 c=collections.defaultdict(list);reject=collections.Counter()
 for r in allrows[side]:
  fam,txt,opts,doc=r['_m']
  if r['family']!='mega':continue
  if fam in oldfam or famtext[fam]&oldtxt:reject['historical_family_or_text']+=1;continue
  if r['pid'] in oldpids or r['id'] in oldids or r['id'] in firstids:reject['historical_person_or_case']+=1;continue
  if r['pid'] in oldgroups[side,r['key']]:reject['historical_aggregate_contributor']+=1;continue
  c[fam].append(r)
 eligible[side]={f:rs for f,rs in c.items() if len({r['pid'] for r in rs})>=4}
 counts[side]={'eligible_families':len(eligible[side]),'excluded':dict(reject)}
print('ELIGIBLE',counts,flush=True)
vfs=sorted(eligible['validation'],key=order)[:3]
vtext=set().union(*(famtext[f] for f in vfs))
tfs=[f for f in sorted(eligible['test'],key=order) if f not in vfs and not famtext[f]&vtext][:3]
if not tfs and len(vfs)>1:
 tfs=[vfs.pop()]
need(vfs and tfs,'insufficient fresh families')
held=set(vfs+tfs);heldtext=set().union(*(famtext[f] for f in held))
selected={};selection={}
for side,fs in [('validation',vfs),('test',tfs)]:
 seen=set();cases=[]
 for fam in fs:
  chosen=[]
  for r in sorted(eligible[side][fam],key=lambda r:order(r['id'])):
   if r['pid'] in seen:continue
   seen.add(r['pid']);chosen.append(r)
   if len(chosen)==4:break
  need(len(chosen)==4,'not enough disjoint participants');cases+=chosen
 selected[side]=cases
 selection[side]={'n':len(cases),'families':len(fs),'distinct_people':len(seen),'hash':sha(json.dumps(sorted(r['id'] for r in cases)))}
need(not ({r['pid'] for r in selected['validation']}&{r['pid'] for r in selected['test']}),'person overlap')
# Aggregate only allowed train rows; no target labels included in index text.
groups={};positions={};train_n=0;excluded=0;train_people=set()
for r in allrows['train']:
 fam,txt,opts,doc=r['_m']
 if fam in held or txt in heldtext:excluded+=1;continue
 n=r['n'];y=r['target'].index(1.);k=r['key'];train_n+=1;train_people.add(r['pid'])
 g=groups.setdefault(k,{'fam':fam,'txt':txt,'opts':opts,'doc':doc,'family':r['family'],'counts':[0]*n,'people':set()})
 need(g['opts']==opts and r['pid'] not in g['people'],'group alignment or duplicate')
 g['counts'][y]+=1;g['people'].add(r['pid'])
 positions.setdefault(n,[0]*n)[y]+=1
need(not train_people&{r['pid'] for rs in selected.values() for r in rs},'train person overlap')
g=[(k,x) for k,x in sorted(groups.items()) if len(x['people'])>=8]
need(g,'empty index')
need(all(x['fam'] not in held and x['txt'] not in heldtext for _,x in g),'held question leak')
# Word/character lexical similarity, equal normalized component weights.
vec=FeatureUnion([('word',TfidfVectorizer(ngram_range=(1,2),sublinear_tf=True)),('char',TfidfVectorizer(analyzer='char_wb',ngram_range=(3,5),sublinear_tf=True))])
mat=vec.fit_transform([x['doc'] for _,x in g])
ks=[1,3,5,10];ts=[.1,.3,1.]
coverage={}
for side,rs in selected.items():
 out=[];labels=[];sim=cosine_similarity(vec.transform([r['_m'][3] for r in rs]),mat);sources=collections.Counter()
 for i,r in enumerate(rs):
  fam,txt,opts,doc=r['_m'];n=r['n'];pool=[j for j,(_,x) in enumerate(g) if set(x['opts'])==set(opts)]
  ranked=sorted(pool,key=lambda j:(-sim[i,j],g[j][0]))[:10]
  neighbors=[]
  for j in ranked:
   _,x=g[j];N=sum(x['counts']);q=[(x['counts'][x['opts'].index(z)]+1)/(N+n) for z in opts]
   neighbors.append({'similarity':float(sim[i,j]),'q':q,'source':x['family'],'support':N})
   sources[x['family']]+=1
  c=positions.get(n,[0]*n);pop=[(x+1)/(sum(c)+n) for x in c]
  candidates={}
  for k in ks:
   for t in ts:
    if not neighbors:q=np.full(n,1/n)
    else:
     a=neighbors[:k];v=np.array([z['similarity'] for z in a])/t;w=np.exp(v-v.max());w/=w.sum();q=np.sum(w[:,None]*np.array([z['q'] for z in a]),axis=0)
    candidates[f'{k}:{t}']=q.tolist()
  out.append({'id':r['id'],'family':sha(fam),'n':n,'prompt':r['prompt'],'population':pop,'retrieval':candidates,'neighbor_count':len(pool),'max_similarity':neighbors[0]['similarity'] if neighbors else 0.})
  labels.append({'id':r['id'],'target':r['target']})
 write(o/f'{side}_inputs.jsonl',out);write(o/f'{side}_labels.jsonl',labels)
 coverage[side]={'covered':sum(r['neighbor_count']>0 for r in out),'n':len(out),'mean_top_similarity':float(np.mean([r['max_similarity'] for r in out])),'top10_neighbor_source_counts':dict(sources)}
rec={'source_revision':br['env_revision'],'source_hashes':{s:fh(p/f'individual_{s}.jsonl') for s in allrows},'history_pilot_sha':fh(p/'pilot.jsonl'),'historical_prior_selection_sha':fh(prev/'selection_receipt.json'),'historical_individual_people_excluded':len(oldpids),'historical_target_families_excluded':len(oldfam),'invalid_option_rows':dict(invalid),'eligibility':counts,'selection':selection,'held_family_digest':sha(json.dumps(sorted(held))),'train_rows':train_n,'excluded_held_train_rows':excluded,'index_groups':len(g),'index_groups_by_source':dict(collections.Counter(x['family'] for _,x in g)),'train_people':len(train_people),'participant_intersections':[0,0,0],'prior_individual_id_overlap':sum(r['id'] in oldids for rs in selected.values() for r in rs),'known_prior_individual_person_overlap':sum(r['pid'] in oldpids for rs in selected.values() for r in rs),'prior_aggregate_contribution_overlap':sum(r['pid'] in oldgroups[s,r['key']] for s,rs in selected.items() for r in rs),'held_train_family_text_overlap':0,'held_val_test_family_overlap':len(set(vfs)&set(tfs)),'held_val_test_text_overlap':len(set().union(*(famtext[f] for f in vfs))&set().union(*(famtext[f] for f in tfs))),'coverage':coverage,'files_sha256':{f.name:fh(f) for f in o.glob('*.jsonl')},'limits':'historical exposure audit limited to available local prior pilot and prior experiment plus conservative first32 exclusion; no proof globally unused persons, semantic duplicates, base training contamination; lexical option alignment only'}
(o/'selection_receipt.json').write_text(json.dumps(rec,indent=2)+'\n');print(json.dumps(rec,indent=2),flush=True)
