"""Freeze external Nasioulas risk choices, group targets and train-only retrieval."""
import csv,json,hashlib,collections,os
from pathlib import Path
import numpy as np
os.umask(0o077)
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(s):return hashlib.sha256(s.encode()).hexdigest()
def fh(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def write(p,rs):
 with open(p,'w') as f:
  for r in rs:f.write(json.dumps(r,allow_nan=False,separators=(',',':'))+'\n')
archive=next(Path('17807046').glob('*.zip'))
need(fh(archive)=='30c32b0a1d0c7c8c05598acbabc4e8c8d13c2e95843908f3ab6ce7cb6fef5dc9','archive hash')
source=next(Path('17807046').rglob('Nasioulas2024_data.csv'))
fields=['MAG_RISKY','P_RISKY','MAG_SURE1','MAG_SURE2','P_SURE','VALENCE']
def key(r):return tuple(float(r[f]) for f in fields)
def order(k):return sha('independent-20261208:'+json.dumps(k))
with open(source) as f:a=list(csv.DictReader(f))
keys={e:{key(r) for r in a if int(r['EXP'])==e} for e in range(1,8)}
need(keys[1]==keys[2]==keys[3]==keys[4],'design')
val=set(sorted(keys[1],key=order)[:4]);train=keys[1]-val;test=keys[5]|keys[6]|keys[7]
need(len(train)==8 and len(val)==4 and len(test)==30 and not(train&val or train&test or val&test),'gamble split')
people={e:{r['EXPID'] for r in a if int(r['EXP'])==e} for e in keys}
need(all(not people[i]&people[j] for i in keys for j in keys if i<j),'participant cross-study')
groups={s:collections.defaultdict(dict) for s in ['train','validation','test']}
for r in a:
 e=int(r['EXP']);k=key(r);s='train' if e<=2 else 'validation' if e<=4 else 'test'
 if k not in {'train':train,'validation':val,'test':test}[s] or r['TRIAL']!='1' or r['FEEDBACK']!='0':continue
 y=r['RISKY_CHOICE'];need(y in ('0','1'),'target')
 pid=r['EXPID'];g=groups[s][(e,k)];need(pid not in g,'duplicate person gamble');g[pid]=int(y)
need([len(groups[s]) for s in groups]==[16,8,42],'group counts')
# Pre-choice information: all selected trials are first in a no-feedback block.
def prompt(e,k):
 mag,pr,sh,sl,ps,v=k
 rh=max(0,mag);rl=min(0,mag)
 info='The participant was informed that no outcome feedback would be provided in this block.' if e!=1 else 'No explicit feedback instruction was given at the start of the block.'
 return f'Predict the choice of a randomly selected human participant in a risky decision experiment, not the mathematically optimal answer. First trial of a block. {info} Option 1 (safe): outcome {sh:g} with probability {ps:g}, otherwise {sl:g}. Option 2 (risky): outcome {rh:g} with probability {pr:g}, otherwise {rl:g}. Which option would the participant choose? Answer only 1 or 2.'
def feature(k):
 m,p,h,l,q,v=k;return [max(0,m),min(0,m),p,h,l,q,v]
tr=list(sorted(groups['train']))
X=np.array([feature(k) for e,k in tr]);mu=X.mean(0);sd=X.std(0);sd[sd==0]=1
X=(X-mu)/sd
counts=[sum(groups['train'][j].values()) for j in tr];ns=[len(groups['train'][j]) for j in tr]
probs=np.array([(c+1)/(n+2) for c,n in zip(counts,ns)])
pop=(sum(counts)+1)/(sum(ns)+2)
rec={'source_sha256':fh(source),'archive_sha256':fh(archive),'raw_rows':len(a),'raw_participant_ids':len(set.union(*people.values())),'raw_studies':7,'gamble_family_counts':{'train':len(train),'validation':len(val),'test':len(test)},'gamble_split_intersections':[len(train&val),len(train&test),len(val&test)],'experiment_id_intersections':0,'split':{},'train_population_risky_probability':pop}
for s,gs in groups.items():
 inputs=[];labels=[]
 for (e,k),d in sorted(gs.items()):
  need(len(d)>=20,'small group')
  dist=np.linalg.norm(X-(np.array(feature(k))-mu)/sd,axis=1);rank=np.argsort(dist,kind='stable')
  retrieval={}
  for nn in [1,3,5,8]:
   for tau in [.5,1.,2.]:
    ix=rank[:nn];z=-dist[ix]**2/(2*tau*tau);w=np.exp(z-z.max());w/=w.sum();retrieval[f'{nn}:{tau}']=float(w@probs[ix])
  ident=sha(json.dumps([e,k]))
  inputs.append(dict(id=ident,experiment=e,family=sha(json.dumps(k)),prompt=prompt(e,k),population=pop,retrieval=retrieval,nearest_distance=float(dist[rank[0]])))
  labels.append(dict(id=ident,experiment=e,choices=d))
 write(s+'_inputs.jsonl',inputs);write(s+'_labels.jsonl',labels)
 rec['split'][s]={'experiments':sorted({e for e,k in gs}),'groups':len(gs),'people':len(set().union(*(set(d) for d in gs.values()))),'response_rows':sum(len(d) for d in gs.values()),'min_group_n':min(map(len,gs.values())),'max_group_n':max(map(len,gs.values())),'group_id_digest':sha(json.dumps(sorted(x['id'] for x in inputs))),'family_id_digest':sha(json.dumps(sorted({x['family'] for x in inputs})))}
rec['files_sha256']={p.name:fh(p) for p in Path('.').glob('*_*.jsonl')}
rec['limitations']='EXPID is a submission identifier; no cross-dataset identity linkage. Distinct lottery tuples, not independent participants per question; 3 held experiments from one publication. No pretraining contamination claim.'
Path('selection_receipt.json').write_text(json.dumps(rec,indent=2)+'\n');print(json.dumps(rec,indent=2))
