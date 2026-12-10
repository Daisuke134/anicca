import csv,hashlib,json,collections,os
from pathlib import Path
os.umask(0o077)
def need(x,m):
 if not x:raise ValueError(m)
def sha(x):return hashlib.sha256(x.encode()).hexdigest()
def fh(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def rows(p):
 with open(p) as f:return [json.loads(l) for l in f]
def write(p,rs):
 with open(p,'w') as f:
  for r in rs:f.write(json.dumps(r,allow_nan=False,separators=(',',':'))+'\n')
prev=Path('/tmp/anicca-independent.WSGdAJ')
old=json.load(open(prev/'selection_receipt.json'))
source=next(prev.rglob('Nasioulas2024_data.csv'))
need(fh(source)==old['source_sha256'],'dev source hash')
need(fh('data.zip')=='3a8d51b268ff9225808e02e8b106dda3775cf87e60ec755a35abac695123e146','test archive')
need(fh('cptcode.py')=='2ab7bc8beef3b94dc5c6bf5173c6b63e8aba3627aebf7e9c3f8f44e882c261d9','CPT source')
need(fh('beast.zip')=='f1757446c0f5ffeac1688fef4b6fcfa7f600b24fe9b0fcd7a2fe3cd6fef69b14','BEAST archive')
meta={}
with open(source) as f:
 for r in csv.DictReader(f):
  e=int(r['EXP']);k=tuple(float(r[x]) for x in ['MAG_RISKY','P_RISKY','MAG_SURE1','MAG_SURE2','P_SURE','VALENCE'])
  m,p,h,l,ps,v=k
  meta[sha(json.dumps([e,k]))]=[h,l,ps,max(0,m),min(0,m),p]
dev={'train':[],'validation':[]};devlabs={'train':[],'validation':[]}
for s in ['train','validation','test']:
 for n in [s+'_inputs.jsonl',s+'_labels.jsonl']:need(fh(prev/n)==old['files_sha256'][n],'dev file hash')
 target='validation' if s=='validation' else 'train'
 for r in rows(prev/(s+'_inputs.jsonl')):
  dev[target].append({'id':r['id'],'lotteries':meta[r['id']],'prompt':r['prompt']})
 devlabs[target]+=rows(prev/(s+'_labels.jsonl'))
for s in dev:
 need({r['id'] for r in dev[s]}=={r['id'] for r in devlabs[s]},'dev join')
 write('dev_'+s+'_inputs.jsonl',dev[s]);write('dev_'+s+'_labels.jsonl',devlabs[s])
# Only behavioral choice TSV, never demographic/clinical rows.
paths=sorted(Path('data').rglob('*task-risk_run-1_beh.tsv'))
groups=collections.defaultdict(lambda:collections.defaultdict(list));raw=missing=excluded=0;people=set();badfiles=0;gcontext=collections.Counter()
for p in paths:
 with open(p) as f:rs=list(csv.DictReader(f,delimiter='\t'))
 raw+=len(rs)
 if len(rs)!=60 or len({r['tnum'] for r in rs})!=60:badfiles+=1;excluded+=len(rs);continue
 pid=p.parent.name;need(pid not in people,'duplicate directory');people.add(pid)
 for r in rs:
  need(r['Blocktype']=='Risk','task')
  if r['select'] not in ('left','right'):need(r['select']=='none' and r['response']=='','bad response');missing+=1;continue
  need(r['response']==('f' if r['select']=='left' else 'j'),'choice button')
  side='left' if 'left' in r['side'] else 'right' if 'right' in r['side'] else None
  need(side is not None,'side')
  prob=round(float(r['winprob']),5);need(0<=prob<=1,'probability')
  groups[prob][pid].append(int(r['select']==side));gcontext[(prob,r['dist'])]+=1
test=[];testlab=[]
for prob,g in sorted(groups.items()):
 id=sha(json.dumps(['Wyngaarden2025','Exp2',prob]))
 test.append({'id':id,'lotteries':[3,3,1,7,0,prob],'prompt':f'Predict the choice of a randomly selected human participant in a risky decision experiment, not the mathematically optimal answer. Option 1 (safe): receive $3 for sure. Option 2 (risky): receive $7 with probability {prob:g}, otherwise $0. Which option would the participant choose? Answer only 1 or 2.'})
 testlab.append({'id':id,'choices':g})
need(len(test)==11,'test probability groups')
need(len(people)==286 and badfiles==1,'file counts')
write('external_inputs.jsonl',test);write('external_labels.jsonl',testlab)
rec={'dev_source_sha256':fh(source),'dev_train_groups':len(dev['train']),'dev_validation_groups':len(dev['validation']),'dev_train_responses':sum(len(r['choices']) for r in devlabs['train']),'dev_validation_responses':sum(len(r['choices']) for r in devlabs['validation']),'external_archive_sha256':fh('data.zip'),'cpt_source_sha256':fh('cptcode.py'),'beast_archive_sha256':fh('beast.zip'),'external_file_count':len(paths),'excluded_duplicate_trial_files':badfiles,'excluded_duplicate_file_rows':excluded,'external_raw_trials':raw,'missing_responses':missing,'external_participant_ids':len(people),'external_participants_with_valid_choices':len(set().union(*(set(g) for g in groups.values()))),'external_scored_trials':sum(len(v) for g in groups.values() for v in g.values()),'external_probability_groups':len(test),'external_probability_distribution_contexts':len(gcontext),'group_counts':{str(k):sum(map(len,v.values())) for k,v in groups.items()},'files_sha256':{p.name:fh(p) for p in Path('.').glob('*.jsonl')},'limits':'Different source study; no cross-source physical identity linkage. All test labels local, metadata only inspected prior to protocol.'}
need(rec['external_raw_trials']==rec['external_scored_trials']+excluded+missing,'denominator')
Path('selection_receipt.json').write_text(json.dumps(rec,indent=2)+'\n');print(json.dumps(rec,indent=2))
