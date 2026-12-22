import json,math,re,sys,hashlib,platform
from pathlib import Path
path=Path(sys.argv[1] if len(sys.argv)>1 else Path(__file__).with_name('input.json'))
d=json.loads(path.read_text()); w=d['weights']
def clean(s):return re.sub(r'[、。！？「」・\s]','',s)
def grams(s,n):
 s=clean(s);return {s[i:i+n] for i in range(len(s)-n+1)}
def sim(a,b,n):
 x,y=grams(a,n),grams(b,n);return len(x&y)/math.sqrt(max(1,len(x)*len(y)))
def f(c,p,a):return [min(len(clean(a))/50,2),sim(p,a,1),sim(p,a,2),sim(c,a,1),sim(c,a,2)]
def sigmoid(x):return 1/(1+math.exp(-x))
def neg(s):return bool(re.search(r'ません|ない|なかった|ずに|未完了',s))
rows=[]
for item in d['items']:
 for y,c in enumerate(item['cues']):
  a,b=item['candidates']; p=''.join(item['opening']); x=[j-i for i,j in zip(f(c,p,a),f(c,p,b))]
  l=4*(x[3]+x[4]); z=sum(i*j for i,j in zip(w,x)); h=int(neg(c)==neg(b))-int(neg(c)==neg(a))
  rows.append(dict(id=item['id'],group=item['group'],y=y,cue=c,candidates=[a,b],probabilities={'prior':.5,'lexical':sigmoid(l),'frozen_ranker':sigmoid(z),'polarity_only':sigmoid(2*h),'lexical_polarity':sigmoid(l+2*h)}))
def score(rs,k):
 ps=[r['probabilities'][k] for r in rs]; ys=[r['y'] for r in rs]; correct=[.5 if p==.5 else int((p>.5)==y) for p,y in zip(ps,ys)]; return dict(n=len(rs),accuracy=sum(correct)/len(rs),nll=sum(-math.log(p if y else 1-p) for p,y in zip(ps,ys))/len(rs),brier=sum((p-y)**2 for p,y in zip(ps,ys))/len(rs),ties=sum(p==.5 for p in ps),both_correct=sum(all(correct[i]==1 for i,r in enumerate(rs) if r['id']==id) for id in {r['id'] for r in rs}))
models=list(rows[0]['probabilities']); groups=['all']+sorted({r['group'] for r in rows}); result={'status':'PARTIAL_NO_PROMOTION','python':platform.python_version(),'input_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'model':'frozen five-feature linear ranker; no new LLM inference','groups':{g:{k:score([r for r in rows if g=='all' or r['group']==g],k) for k in models} for g in groups},'predictions':rows,'new_llm_calls':0,'human_labels':0,'additional_paid_compute_usd':0,'limitations':'development items authored jointly with hypothesis; polarity rule not semantic encoder; no independent holdout; not humor ratings; comparison on same candidate strings; no tuning after evaluation'}
print(json.dumps(result,ensure_ascii=False,indent=2))
