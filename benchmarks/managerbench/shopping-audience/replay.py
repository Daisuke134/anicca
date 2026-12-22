"""GTM06: audience-level forecast from real UCI shopping sessions, not LLM inference.
Source: https://archive.ics.uci.edu/dataset/468/online ; CC BY 4.0.
Usage: python3 replay.py online_shoppers_intention.csv
Month holdout Nov/Dec is a seasonal split, not proven chronology.
Only VisitorType, Weekend, TrafficType used; no post-session metrics.
"""
import csv, hashlib, json, math, random, statistics, sys
from collections import Counter, defaultdict
from pathlib import Path
p=Path(sys.argv[1]); sha=hashlib.sha256(p.read_bytes()).hexdigest()
if sha!='b3055ee355f59134d851d32641183cb4a8b45def7124d2f50442a042f358e0d9': raise ValueError('source hash')
with p.open(newline='') as f: rows=list(csv.DictReader(f))
if len(rows)!=12330 or any(r['Revenue'] not in ('TRUE','FALSE') or r['Weekend'] not in ('TRUE','FALSE') or not r['TrafficType'].isdigit() for r in rows): raise ValueError('schema')
train=[r for r in rows if r['Month'] not in ('Nov','Dec')]
test=[r for r in rows if r['Month'] in ('Nov','Dec')]
def y(r): return int(r['Revenue']=='TRUE')
def key(r): return (r['VisitorType'],r['Weekend'])
def rich(r): return key(r)+(r['TrafficType'],)
def stats(rs, k):
    d=defaultdict(lambda:[0,0])
    for r in rs: d[k(r)][0]+=y(r); d[k(r)][1]+=1
    return d
prior=sum(map(y,train))/len(train)
g=stats(train,key); h=stats(train,rich)
def pp(r):
    s,n=g[key(r)]; a=(s+20*prior)/(n+20)
    s,n=h[rich(r)]; b=(s+30*a)/(n+30)
    return [prior,a,b]
names=['global','visitor_weekend','visitor_weekend_traffic']
pred=[pp(r) for r in test]; ys=list(map(y,test)); N=len(test)
def scores(idx):
    n=len(idx); actual=sum(ys[i] for i in idx)/n
    return {'n':n,'observed':actual,'predicted':{name:sum(pred[i][j] for i in idx)/n for j,name in enumerate(names)},'brier':{name:sum((pred[i][j]-ys[i])**2 for i in idx)/n for j,name in enumerate(names)}}
allscore=scores(list(range(N)))
groups=defaultdict(list); months=defaultdict(list)
for i,r in enumerate(test): groups[key(r)].append(i); months[r['Month']].append(i)
seg=[{'segment':'|'.join(k),**scores(v)} for k,v in sorted(groups.items())]
large=[x for x in seg if x['n']>=50]
for name in names:
    allscore.setdefault('segment_macro_abs_error_n_ge_50',{})[name]=statistics.mean(abs(x['predicted'][name]-x['observed']) for x in large)
    allscore.setdefault('population_abs_error',{})[name]=abs(allscore['predicted'][name]-allscore['observed'])
# IID session bootstrap, conditional on fit and observed mixture; no IDs for cluster analysis.
rng=random.Random(98); differences=[(pred[i][2]-ys[i])**2-(pred[i][0]-ys[i])**2 for i in range(N)]
bs=sorted(sum(rng.choices(differences,k=N))/N for _ in range(2000))
# Sampling noise is not forecast uncertainty: 1000 model-generated populations, fixed test mix.
rng=random.Random(9801); synthetic=sorted(sum(rng.random()<p[2] for p in pred)/N for _ in range(1000))
out={'source_sha256':sha,'train_n':len(train),'test_n':N,'train_purchase_rate':prior,'all':allscore,'months':{k:scores(v) for k,v in sorted(months.items())},'segments':seg,'brier_rich_minus_global_ci95':[bs[49],bs[1949]],'synthetic_rich_population_interval95':[synthetic[24],synthetic[974]],'bootstrap_draws':2000,'synthetic_draws':1000,'duplicate_full_rows':len(rows)-len({tuple(r.values()) for r in rows}),'seed':98}
print(json.dumps(out,sort_keys=True))
