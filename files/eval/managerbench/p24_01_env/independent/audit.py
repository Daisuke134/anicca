"""Independently recompute dataset selection/labels and scope of historical source audit."""
import csv,json,hashlib,collections,math
from pathlib import Path
def need(ok,msg):
 if not ok:raise ValueError(msg)
def fh(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def digest(s):return hashlib.sha256(s.encode()).hexdigest()
def read(p):
 with open(p) as f:return [json.loads(l) for l in f]
sel=json.load(open('selection_receipt.json')); ev=json.load(open('eval_receipt.json'))
for n,h in sel['files_sha256'].items():need(fh(n)==h,'file integrity')
need(fh('selection_receipt.json')==ev['selection_sha256'],'selection receipt')
need(fh('validation_config.json')==ev['config_sha256'],'frozen config')
data=next(Path('17807046').rglob('Nasioulas2024_data.csv'));need(fh(data)==sel['source_sha256'],'raw')
sides=['train','validation','test'];inp={s:{r['id']:r for r in read(s+'_inputs.jsonl')} for s in sides}
lab={s:{r['id']:r for r in read(s+'_labels.jsonl')} for s in sides}
allids=set().union(*(set(v) for v in inp.values()))
direct=collections.defaultdict(dict)
with open(data) as f:
 for r in csv.DictReader(f):
  if r['TRIAL']!='1' or r['FEEDBACK']!='0':continue
  e=int(r['EXP'])
  k=tuple(float(r[n]) for n in ['MAG_RISKY','P_RISKY','MAG_SURE1','MAG_SURE2','P_SURE','VALENCE'])
  g=digest(json.dumps([e,k]))
  if g not in allids:continue
  need(r['EXPID'] not in direct[g],'duplicate')
  direct[g][r['EXPID']]=int(r['RISKY_CHOICE'])
need(set(direct)==allids,'coverage')
sets=[];famsets=[];exps=[]
for s in sides:
 need(set(inp[s])==set(lab[s]),'join')
 for g,x in lab[s].items():need(x['choices']==direct[g],'raw label mismatch')
 sets.append(set().union(*(set(direct[g]) for g in inp[s])))
 famsets.append({r['family'] for r in inp[s].values()})
 exps.append({r['experiment'] for r in inp[s].values()})
for z in (sets,famsets,exps):need(all(not z[i]&z[j] for i in range(3) for j in range(i+1,3)),'overlap')
train=[y for g in inp['train'] for y in direct[g].values()]
prior=(sum(train)+1)/(len(train)+2)
for s in sides:
 for r in inp[s].values():
  need(abs(r['population']-prior)<1e-12,'prior')
  need(len(r['retrieval'])==12 and all(0<v<1 and math.isfinite(v) for v in r['retrieval'].values()),'retrieval probabilities')
  need('choices' not in r and 'target' not in r,'input target field')
# Scoped source-name checks, not all training rows.
historical={}
for f in ['psych_card','behavior_card','simbench_license','psych_repo']:
 t=Path(f).read_text().lower()
 historical[f]={'sha256':fh(f),'nasioulas_name_count':t.count('nasioulas'),'zenodo_record_count':t.count('17807046')}
meta={}
for f in ['psych_info','behavior_info','simbench_info']:
 d=json.load(open(f));meta[f]={'revision':d.get('sha'),'license':d.get('cardData',{}).get('license')}
res={'groups_independently_reconstructed':len(direct),'responses_independently_reconstructed':sum(map(len,direct.values())),'participant_intersections':[0,0,0],'gamble_family_intersections':[0,0,0],'experiment_intersections':[0,0,0],'population_prior_recomputed':prior,'retrieval_probability_values_checked':len(direct)*12,'source_name_checks':historical,'source_metadata':meta,'limits':'source name search is not full corpus or semantic audit. Repo code search plus v0 data card known Hillstrom; prior adapter known Twin/Mega. Full historical v4 and base pretraining provenance unknown. No cross-source physical person linking.'}
Path('audit_receipt.json').write_text(json.dumps(res,indent=2)+'\n');print(json.dumps(res,indent=2))
