import json,csv,hashlib,collections,os
from pathlib import Path
os.umask(0o077)
def need(x,m):
 if not x:raise ValueError(m)
def fh(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def sha(x):return hashlib.sha256(json.dumps(x,sort_keys=True).encode()).hexdigest()
def rows(p):
 with open(p) as f:return [json.loads(l) for l in f]
def write(p,rs):
 with open(p,'w') as f:
  for r in rs:f.write(json.dumps(r,allow_nan=False)+'\n')
def canon(x):
 h,l,p,H,L,P=x;sc=max(abs(h),abs(l),abs(H),abs(L),1e-12)
 return tuple(round(z,10) for z in (h/sc,l/sc,p,H/sc,L/sc,P))
def prompt(k):
 h,l,p,H,L,P=k
 return f'Predict the choice of a randomly selected human participant, not the mathematically optimal answer. Option 1: receive {h:g} with probability {p:g}, otherwise {l:g}. Option 2: receive {H:g} with probability {P:g}, otherwise {L:g}. Answer only 1 or 2.'
prior=Path('/tmp/anicca-independent.WSGdAJ');theory=Path('/tmp/anicca-theory.Aegcaq')
sel=json.load(open(prior/'selection_receipt.json'));th=json.load(open(theory/'selection_receipt.json'))
for n in ['train_inputs.jsonl','train_labels.jsonl','validation_inputs.jsonl','validation_labels.jsonl']:need(fh(prior/n)==sel['files_sha256'][n],'dev source hash')
for n in ['dev_train_inputs.jsonl','dev_validation_inputs.jsonl']:need(fh(theory/n)==th['files_sha256'][n],'lottery metadata hash')
meta={r['id']:r['lotteries'] for n in ['dev_train_inputs.jsonl','dev_validation_inputs.jsonl'] for r in rows(theory/n)}
ins={s:[] for s in ['train','validation','external']};labs={s:[] for s in ins}
for s in ['train','validation']:
 lab={r['id']:r['choices'] for r in rows(prior/(s+'_labels.jsonl'))}
 for r in rows(prior/(s+'_inputs.jsonl')):
  k=meta[r['id']];y=list(lab[r['id']].values());need(all(v in (0,1) for v in y),'binary')
  ins[s].append({'id':r['id'],'study':'Nasioulas','lotteries':k,'prompt':prompt(k)})
  labs[s].append({'id':r['id'],'q':sum(y)/len(y),'n':len(y)})
need([len(ins[s]) for s in ['train','validation']]==[16,8],'nasi groups')
# External metadata and eligible row rule fixed, labels stored separately.
need(fh('teens.csv')=='0f0cef145b15f8f1268ec001ddfae9082fc9465cf52159545767c654555b5191','external hash')
need(hashlib.md5(Path('teens.csv').read_bytes()).hexdigest()=='9f7305ea308e423ac604453a4d465302','external MD5')
with open('teens.csv',encoding='latin1') as f:
 ext=[r for r in csv.DictReader(f) if r['yeardone']=='2023' and r['newdesignhl']=='1' and all(r['prob'+str(i)] in ('0','1') for i in range(1,7))]
need(len(ext)==len({r['row ID'] for r in ext})==966,'external eligibility')
extkeys=set()
for i in range(6):
 p=i/5;k=[10,8,p,20,2,p];extkeys.add(canon(k));ident=sha(['gumball',i])
 ins['external'].append({'id':ident,'study':'Gumball','lotteries':k,'prompt':prompt(k)})
 labs['external'].append({'id':ident,'choices':{r['row ID']:int(r['prob'+str(i+1)]) for r in ext}})
trainkeys={canon(r['lotteries']) for r in ins['train']}
overlap={r['id'] for r in ins['validation'] if canon(r['lotteries']) in trainkeys}
ins['validation']=[r for r in ins['validation'] if r['id'] not in overlap]
labs['validation']=[r for r in labs['validation'] if r['id'] not in overlap]
need(ins['validation'],'no Nasi validation')
seen={canon(r['lotteries']) for s in ['train','validation'] for r in ins[s]}
need(not seen&extkeys,'existing dev/test overlap')
p=theory/'beast/CPC18_data.csv';need(fh(p)=='71c81d58ed3f11d6750c770c214294cbc0a64ae6315fcbed333d1b93b40d92f5','CPC hash')
reasons=collections.Counter()
with open(p) as f:
 for i,r in enumerate(csv.DictReader(f),1):
  if r['Train_Test']!='Train':reasons['official_test_excluded']+=1;continue
  if i in (13,20):reasons['author_duplicates']+=1;continue
  if r['LotShapeA']!='-' or r['LotShapeB']!='-' or float(r['Amb'])!=0 or float(r['Corr'])!=0:reasons['complex']+=1;continue
  k=[float(r[x]) for x in ['Ha','La','pHa','Hb','Lb','pHb']];c=canon(k)
  if c in seen or c in extkeys:reasons['exact_duplicate_or_overlap']+=1;continue
  seen.add(c);ident=sha(['cpc',c]);side='validation' if int(sha(['moe1210',c])[:8],16)%5==0 else 'train'
  q=float(r['B.1']);need(0<=q<=1,'rate')
  ins[side].append({'id':ident,'study':'CPC18','lotteries':k,'prompt':prompt(k)})
  labs[side].append({'id':ident,'q':q,'n':None})
for s in ins:
 write(s+'_inputs.jsonl',ins[s]);write(s+'_labels.jsonl',labs[s])
groups={s:dict(collections.Counter(r['study'] for r in ins[s])) for s in ins}
need(all(groups[s].get('CPC18',0)>0 for s in ['train','validation']),'CPC coverage')
v={canon(r['lotteries']) for r in ins['validation']};t={canon(r['lotteries']) for r in ins['train']}
need(not v&t and not (v|t)&extkeys,'split overlap')
rec={'groups':groups,'nasi_validation_normalized_overlap_removed':len(overlap),'cpc_exclusions':dict(reasons),'nasioulas_original_train_responses':sum(r['n'] for r in labs['train'] if r['n'] is not None),'nasioulas_original_validation_responses':sum(r['n'] for r in labs['validation'] if r['n'] is not None),'external_rows':966,'external_choices':5796,'normalized_lottery_overlap':0,'source_sha256':{'CPC18':fh(p),'Gumball':fh('teens.csv')},'files_sha256':{p.name:fh(p) for p in Path('.').glob('*_*.jsonl')},'limits':'CPC18 aggregate rates, no raw denominator/participant audit. Prior expert fit used Nasioulas retired test, unchanged; router uses original train/val only. Gumball release subset, not original paper analytic cohort.'}
Path('selection_receipt.json').write_text(json.dumps(rec,indent=2)+'\n');print(json.dumps(rec))
