import json,csv,collections,hashlib,os
from pathlib import Path
os.umask(0o077)
def need(x,m):
 if not x:raise ValueError(m)
def fh(p):return hashlib.file_digest(open(p,'rb'),'sha256').hexdigest()
def read(p):return [json.loads(x) for x in open(p)]
def write(p,rs):
 with open(p,'w') as f:
  for r in rs:f.write(json.dumps(r,allow_nan=False)+'\n')
old=Path('/tmp/anicca-theory.Aegcaq');s=json.load(open(old/'selection_receipt.json'))
for n in ['dev_train_inputs.jsonl','dev_train_labels.jsonl','dev_validation_inputs.jsonl','dev_validation_labels.jsonl']:
 need(fh(old/n)==s['files_sha256'][n],'dev hash');Path(n).write_bytes((old/n).read_bytes())
need(fh('part2.tab')=='021333bdc007fc473bdf5d1e53c7b9ec6007ee73836a802e7a039dbd908c0cd6','source')
dv=json.load(open('dv.json'))['data']['latestVersion'];d=next(f['dataFile'] for f in dv['files'] if f['dataFile']['id']==13874783)
need(hashlib.md5(Path('part2_original.csv').read_bytes()).hexdigest()==d['checksum']['value'],'MD5')
def canon(x):
 h,l,p,H,L,P=x;sc=max(abs(h),abs(l),abs(H),abs(L),1e-12)
 return tuple(round(v,10) for v in (h/sc,l/sc,p,H/sc,L/sc,P))
dev={canon(r['lotteries']) for f in ['dev_train_inputs.jsonl','dev_validation_inputs.jsonl'] for r in read(f)}
g=collections.defaultdict(lambda:collections.defaultdict(list));n=0
for r in csv.DictReader(open('part2.tab'),delimiter='\t'):
 for i in [1,2]:
  if r['decision'+str(i)]!='AB':continue
  c=r['choice'+str(i)];need(c in ('A','B'),'choice')
  p=float(r['p']);H=float(r['H']);k=(round(30*p,8),round(30*p,8),1.,H,0.,p)
  g[k][r['id']].append(int(c=='B'));n+=1
need(n==16816 and len(g)==24,'denominator')
ins=[];labs=[];exclude=0
for k,ys in sorted(g.items()):
 if canon(k) in dev:exclude+=sum(map(len,ys.values()));continue
 M,_,_,H,_,p=k
 ident=hashlib.sha256(json.dumps(k).encode()).hexdigest()
 ins.append({'id':ident,'lotteries':list(k),'prompt':f'Predict the choice of a randomly selected human participant, not the mathematically optimal answer. Option 1: receive {M:g} dollars for sure. Option 2: receive {H:g} dollars with probability {p:g}, otherwise zero dollars. Answer only 1 or 2.'})
 labs.append({'id':ident,'choices':ys})
write('external_inputs.jsonl',ins);write('external_labels.jsonl',labs)
rec={'source_sha256':fh('part2.tab'),'original_csv_sha256':fh('part2_original.csv'),'source_md5':d['checksum']['value'],'dataset_version':str(dv['versionNumber'])+'.'+str(dv['versionMinorNumber']),'dev_train_groups':58,'dev_validation_groups':8,'raw_AB_choices':n,'excluded_normalized_overlap_responses':exclude,'test_groups':len(ins),'test_people':len(set().union(*(set(r['choices']) for r in labs))),'test_responses':sum(len(v) for r in labs for v in r['choices'].values()),'files_sha256':{f.name:fh(f) for f in Path('.').glob('*_*.jsonl')}}
Path('selection_receipt.json').write_text(json.dumps(rec,indent=2)+'\n');print(json.dumps(rec))
