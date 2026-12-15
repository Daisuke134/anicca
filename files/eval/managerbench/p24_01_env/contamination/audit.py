"""Audit source-builder exposure, not an unavailable historical checkpoint's training manifest."""
import sys,json,hashlib,os,collections
from pathlib import Path
import pyarrow.parquet as pq
sys.path.insert(0,str(Path.cwd()))
from twin_2k_500_env.conversion import canonical_pid,participant_splits,normalize_text,questions
from twin_2k_500_env.single_question import QUESTION_MARKER
from upstream_builder import adapt_twin2k,participant_split
def require(x,msg):
    if not x: raise ValueError(msg)
m=json.load(open('manifest.json'))
root=Path('.reference/Twin-2K-500/wave_split/chunks')
paths=sorted(root.glob('*.parquet'))
require(len(paths)==7,'raw files')
def rows(paths):
 for p in paths:
  for batch in pq.ParquetFile(p).iter_batches(columns=['pid','wave1_3_persona_json','wave4_Q_wave4_A'],batch_size=16):
   yield from batch.to_pylist()
pids=[canonical_pid(r['pid']) for r in rows(paths)]
split=participant_splits(pids)
require(len(split)==2058,'participants')
def key(q):
 return normalize_text(q.get('QuestionText',''))
test_texts=set();val_texts=set(); train_texts=set();counts=collections.Counter(); wave_ids={s:set() for s in ['train','validation','test']}; texts_by_study=collections.defaultdict(set)
for s,ps in m['configs']['single_question'].items():
 for path in ps:
  for b in pq.ParquetFile(path).iter_batches(columns=['pid','study','question_id','prompt'],batch_size=64):
   for r in b.to_pylist():
    require(split[canonical_pid(r['pid'])]==s,'split mismatch')
    counts[s]+=1
    target=json.JSONDecoder().raw_decode(r['prompt'][2]['content'].removeprefix(QUESTION_MARKER))[0]
    q=next(q for q in target if q['QuestionID']==r['question_id'])
    k=key(q)
    if k:
     {'train':train_texts,'validation':val_texts,'test':test_texts}[s].add(k)
     if s=='test':texts_by_study[r['study']].add(k)
    if r['study']=='wave4':wave_ids[s].add(r['question_id'])
def replay(nchunks,strict):
 os.environ['TWIN_COHORT']='sex_age'
 groups=collections.defaultdict(collections.Counter)
 raw=collections.Counter(); people=collections.defaultdict(set); qids=set()
 for r in rows(paths[:nchunks]):
  pid=canonical_pid(r['pid']); side=split[pid]
  if strict and side!='train':continue
  for qid,profile,stim,opts,pick in adapt_twin2k([r]):
   raw[side]+=1; people[side].add(pid);qids.add(qid.removeprefix('twin2k-'))
   groups[qid,profile,stim,tuple(opts)][side]+=1
 # replicate min-n=8 and historical question split, before SimBench ngram/cap filters
 keep={k:v for k,v in groups.items() if sum(v.values())>=8}
 side=participant_split([k[0] for k in keep],.1,20261203)
 train={k:v for k,v in keep.items() if side[k[0]]=='train'}
 def exposure(g,s):return sum(v[s] for v in g.values())
 train_q={k[0].removeprefix('twin2k-') for k in train}
 train_stim={normalize_text(k[2]) for k in train if normalize_text(k[2])}
 return {'chunks':nchunks,'filter_people_before_aggregation':strict,'raw_picks_by_env_split':dict(raw),'unique_contributing_people_by_env_split':{s:len(v) for s,v in people.items()},'raw_question_ids':len(qids),'kept_cohort_question_groups_min8':len(keep),'builder_train_groups_before_simbench_filter_cap':len(train),'builder_train_groups_using_env_test_labels':sum(v['test']>0 for v in train.values()),'builder_train_groups_using_env_validation_labels':sum(v['validation']>0 for v in train.values()),'env_test_raw_picks_in_builder_train_groups':exposure(train,'test'),'env_validation_raw_picks_in_builder_train_groups':exposure(train,'validation'),'builder_train_unique_wave4_qids':len(train_q),'builder_train_qid_overlap_env_test_wave4':len(train_q&wave_ids['test']),'builder_train_exact_normalized_stimulus_overlap_env_test':len(train_stim&test_texts),'test_study_exact_stimulus_overlaps':{s:len(train_stim&t) for s,t in texts_by_study.items()}}
result={'env_revision':'cdcf9465217d2b80aea03bb67c44d941eec6344a','builder_git_blob':'d015213b826d76e453a41eb6fa4d92f0b83d9ea3','source_people':len(split),'env_counts':dict(counts),'people_by_split':dict(collections.Counter(split.values())),'question_text_unique':{'train':len(train_texts),'validation':len(val_texts),'test':len(test_texts)},'train_test_exact_text_overlap':len(train_texts&test_texts),'train_validation_exact_text_overlap':len(train_texts&val_texts),'test_wave4_qids':len(wave_ids['test']),'replays':[replay(2,False),replay(7,False),replay(7,True)],'limitations':'Current builder reproduction using pinned upstream data; min_n=8, sex_age, seed20261203, before SimBench filter and source cap. No exact v4 artifact or original row manifest; not measured historical checkpoint contamination. Shared question across held people is intentional in person holdout; distinct question holdout separate. Exact normalized text alone does not establish semantic equivalence. No raw IDs/questions exported.'}
Path('contamination/audit_receipt.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
