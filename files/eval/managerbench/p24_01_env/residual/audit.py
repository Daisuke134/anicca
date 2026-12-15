"""Independent original CSV reconstruction and aggregate score audit."""
import csv,json,hashlib,math,collections
from pathlib import Path
def need(x,m):
 if not x:raise ValueError(m)
def fh(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):
 with open(p) as f:return [json.loads(l) for l in f]
s=json.load(open('selection_receipt.json'));e=json.load(open('eval_receipt.json'))
for p,h in s['files_sha256'].items():need(fh(p)==h,'selection hash')
for p,h in [('selection_receipt.json',e['selection_sha256']),('beast.json',e['beast_sha256']),('validation_config.json',e['config_sha256']),('residual_heads.pt',e['heads_sha256'])]:need(fh(p)==h,'receipt hash')
def source(p,sep):
 g=collections.defaultdict(lambda:collections.defaultdict(list))
 with open(p) as f:
  for r in csv.DictReader(f,delimiter=sep):
   for i in ('1','2'):
    if r['decision'+i]!='AB':continue
    p=float(r['p']);H=float(r['H']);M=round(p*30,8);k=(M,M,1.,H,0.,p)
    need(r['choice'+i] in ('A','B'),'choice')
    g[k][r['id']].append(int(r['choice'+i]=='B'))
 return g
a=source('part2_original.csv',',');b=source('part2.tab','\t')
need(dict(a)==dict(b),'source equivalence')
inp=read('external_inputs.jsonl');lab={r['id']:r['choices'] for r in read('external_labels.jsonl')}
need(len(a)==len(inp)==24,'conditions')
for r in inp:need(dict(a[tuple(r['lotteries'])])==lab[r['id']],'labels')
def ce(p,q):
 p=min(1-1e-12,max(1e-12,p));return -q*math.log(p)-(1-q)*math.log1p(-p)
n=sum(len(v) for g in a.values() for v in g.values())
need(n==16816,'response count')
max_error=0.
for k,score in e['scores'].items():
 ls=[];micro=0
 for r in e['curves']:
  ys=[x for v in a[tuple(r['lotteries'])].values() for x in v];q=sum(ys)/len(ys)
  need(len(ys)==r['n'] and abs(q-r['observed'])<1e-12,'curve')
  p=r['predictions'][k];ls.append(ce(p,q));micro+=sum(ce(p,y) for y in ys)
 err=max(abs(sum(ls)/len(ls)-score['macro_ce']),abs(micro/n-score['micro_nll']));max_error=max(max_error,err);need(err<1e-8,'score')
out={'raw_original_csv_sha256':fh('part2_original.csv'),'tsv_sha256':fh('part2.tab'),'original_csv_tsv_AB_equivalence':True,'raw_responses_reconstructed':n,'groups':len(a),'people':len(set().union(*(set(g) for g in a.values()))),'all_scores_recomputed':len(e['scores']),'max_score_abs_error':max_error,'tolerance':1e-8,'initial_failure':'1e-10 tolerance too strict for float32 residual probability; float64 independent arithmetic differs by < 1e-8; no predictions changed','selected_alpha':e['config']['alpha'],'limitations':'Independent aggregate metric arithmetic, not separate native inference; source-name searches not full corpus audit.'}
Path('audit_receipt.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out))
