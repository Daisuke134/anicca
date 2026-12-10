"""Independent raw-response and frozen-router arithmetic audit."""
import csv,json,hashlib,math
from pathlib import Path
def need(x,m):
 if not x:raise ValueError(m)
def fh(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):
 with open(p) as f:return [json.loads(l) for l in f]
s=json.load(open('selection_receipt.json'));e=json.load(open('eval_receipt.json'));w=json.load(open('router_weights.json'))
for p,h in s['files_sha256'].items():need(fh(p)==h,'selection file')
for p,h in [('selection_receipt.json',e['selection_sha256']),('beast.json',e['beast_sha256']),('router_weights.json',e['router_weights_sha256']),('validation_config.json',e['validation_config_sha256'])]:need(fh(p)==h,'receipt')
need(fh('teens.csv')==s['source_sha256']['Gumball'],'source hash')
# Independent column-index reconstruction, never export row-level data.
with open('teens.csv',encoding='latin1') as f:
 reader=csv.reader(f);header=next(reader);j={k:header.index(k) for k in ['row ID','yeardone','newdesignhl']+['prob'+str(i) for i in range(1,7)]}
 raw=[]
 for row in reader:
  if row[j['yeardone']]!='2023' or row[j['newdesignhl']]!='1':continue
  y=[row[j['prob'+str(i)]] for i in range(1,7)]
  if all(v in ('0','1') for v in y):raw.append((row[j['row ID']],tuple(map(int,y))))
need(len(raw)==len({x[0] for x in raw})==966,'row count')
inputs=read('external_inputs.jsonl');labels={x['id']:x['choices'] for x in read('external_labels.jsonl')}
for i,r in enumerate(inputs):
 need(r['lotteries']==[10,8,i/5,20,2,i/5],'lottery')
 need({k:y[i] for k,y in raw}==labels[r['id']],'labels')
def ce(p,y):
 return -y*math.log(p)-(1-y)*math.log1p(-p)
def soft(v):
 m=max(v);a=[math.exp(z-m) for z in v];return [z/sum(a) for z in a]
keys=w['config']['expert_keys'];static=soft(w['static_bias']);maxerr=0
for i,c in enumerate(e['curves']):
 q=sum(y[i] for _,y in raw)/len(raw);need(abs(q-c['observed'])<1e-12,'observed')
 ps=[c['predictions'][k] for k in keys];need(abs(sum(a*b for a,b in zip(ps,static))-c['predictions']['static_stack'])<1e-12,'static')
 h,l,p,H,L,P=[10,8,i/5,20,2,i/5];scale=20;h,l,H,L=[x/scale for x in [h,l,H,L]]
 ev=H*P+L*(1-P)-h*p-l*(1-p);sd=abs(H-L)*math.sqrt(P*(1-P))-abs(h-l)*math.sqrt(p*(1-p));avg=sum(ps)/len(ps);spread=math.sqrt(sum((v-avg)**2 for v in ps)/len(ps))
 f=[h,l,p,H,L,P,ev,sd,spread];z=[(x-m)/v for x,m,v in zip(f,w['mean'],w['std'])]
 logits=[b+sum(z[j]*w['context_W'][j][k] for j in range(len(z))) for k,b in enumerate(w['context_bias'])];g=soft(logits)
 need(max(abs(g[k]-c['context_weights'][keys[k]]) for k in range(len(g)))<1e-12,'gate')
 need(abs(sum(a*b for a,b in zip(ps,g))-c['predictions']['context_router'])<1e-12,'context mix')
for k,score in e['test_scores'].items():
 vals=[ce(c['predictions'][k],sum(y[i] for _,y in raw)/len(raw)) for i,c in enumerate(e['curves'])]
 err=abs(sum(vals)/len(vals)-score['macro_ce']);maxerr=max(err,max(abs(sum(ce(c['predictions'][k],y[i]) for _,y in raw for i,c in enumerate(e['curves']))/(len(raw)*6)-score['micro_nll']),0))
 need(maxerr<1e-10,'score')
out={'raw_choices_reconstructed':len(raw)*6,'unique_release_row_ids':len(raw),'groups':len(inputs),'models_recomputed':len(e['test_scores']),'max_score_error':maxerr,'static_weights':dict(zip(keys,static)),'static_router_recomputed':True,'context_router_recomputed':True,'limits':'raw labels and arithmetic only; not independent native forward repetition; row ID not cross-source physical identity; no school-cluster inference'}
Path('audit_receipt.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
