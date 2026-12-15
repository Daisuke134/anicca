"""Independent raw choice reconstruction and aggregate metric verification."""
import csv,json,hashlib,math,collections
from pathlib import Path
def need(x,msg):
 if not x:raise ValueError(msg)
def fh(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):
 with open(p) as f:return [json.loads(l) for l in f]
s=json.load(open('selection_receipt.json'));t=json.load(open('theory_receipt.json'));e=json.load(open('eval_receipt.json'))
for p,h in s['files_sha256'].items():need(fh(p)==h,'selection file hash')
for p,h in t['theory_prediction_sha256'].items():need(fh(p+'_theory.jsonl')==h,'theory file hash')
need(fh('selection_receipt.json')==e['selection_sha256'] and fh('theory_receipt.json')==e['theory_receipt_sha256'] and fh('validation_config.json')==e['config_sha256'],'receipt digest')
test=read('external_inputs.jsonl');labels={r['id']:r['choices'] for r in read('external_labels.jsonl')}
expected={r['lotteries'][-1]:labels[r['id']] for r in test}
actual=collections.defaultdict(lambda:collections.defaultdict(list))
bad=missing=0;paths=list(Path('data').rglob('*task-risk_run-1_beh.tsv'))
for path in paths:
 with path.open() as f: rows=list(csv.DictReader(f,delimiter='\t'))
 if len(rows)!=60 or len(set(r['tnum'] for r in rows))!=60:bad+=len(rows);continue
 for r in rows:
  if r['response']=='':missing+=1;continue
  # Independent use of response key and displayed side rather than select field.
  side=r['side'].replace('"','').replace('[','').replace(']','')
  need(side in ('left','right') and r['response'] in ('f','j'),'coding')
  val=int((r['response']=='f')==(side=='left'))
  actual[round(float(r['winprob']),5)][path.parent.name].append(val)
need(dict(actual)==expected,'external raw mismatch')
need(bad==120 and missing==158,'exclusions')
n=sum(len(y) for g in actual.values() for y in g.values());need(n==17002,'n')
curves={r['win_probability']:r for r in e['curves']}
def ce(p,q):
 p=min(1-1e-12,max(1e-12,p));return -q*math.log(p)-(1-q)*math.log1p(-p)
for k,score in e['scores'].items():
 losses=[];micro=0
 for p,g in actual.items():
  ys=[a for v in g.values() for a in v];q=sum(ys)/len(ys);r=curves[p]
  need(abs(q-r['observed_risky_rate'])<1e-12 and len(ys)==r['n'],'curve')
  z=r['predictions'][k];losses.append(ce(z,q));micro+=sum(ce(z,y) for y in ys)
 need(abs(sum(losses)/len(losses)-score['macro_ce'])<1e-12 and abs(micro/n-score['micro_nll'])<1e-10,'metric')
# Compare exact normalized payoff/probability representations in local development/test inputs.
def canon(r):
 h,l,p,H,L,P=r['lotteries'];m=max(abs(h),abs(l),abs(H),abs(L),1e-12)
 return tuple(round(x,10) for x in (h/m,l/m,p,H/m,L/m,P))
dev=read('dev_train_inputs.jsonl')+read('dev_validation_inputs.jsonl')
raw_overlap=len({tuple(r['lotteries']) for r in dev}&{tuple(r['lotteries']) for r in test})
normalized_overlap=len({canon(r) for r in dev}&{canon(r) for r in test})
res={'external_responses_independent':n,'external_groups':len(actual),'participants':len(set().union(*(set(g) for g in actual.values()))),'all_raw_labels_match':True,'all_model_metrics_recomputed':len(e['scores']),'raw_lottery_overlap':raw_overlap,'normalized_lottery_overlap':normalized_overlap,'source_name_audit':'GitHub default-branch searches Wyngaarden,15685372,risk-ambiguity-DataInBrief returned 0 results; not full corpus audit','limitations':'No cross-source physical identity linkage, semantic/pretraining/full historical training manifest unknown; aggregate scores from recorded predictions, not independent native forward replication.'}
Path('audit_receipt.json').write_text(json.dumps(res,indent=2)+'\n');print(json.dumps(res,indent=2))
