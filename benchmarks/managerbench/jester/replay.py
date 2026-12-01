"""Exploratory Jester research-only replay. No jokes or user-level rows exported.
Goldberg et al., Eigentaste, Information Retrieval 4(2), 133-151 (2001).
https://goldberg.berkeley.edu/jester-data/ ; freely available for acknowledged research.
Usage: python3 -m pip install --target deps xlrd==2.0.1
PYTHONPATH=deps python3 replay.py jester-data-1.xls
"""
import hashlib, json, math, random, statistics, sys, collections
from pathlib import Path
import xlrd
path=Path(sys.argv[1])
digest=hashlib.sha256(path.read_bytes()).hexdigest()
if digest!='3ca13556845030a9bfa6953e9dbaf0365380f7f7c465a4604eb876abb8ae8de0': raise ValueError('source hash')
sheet=xlrd.open_workbook(str(path),on_demand=True).sheet_by_index(0)
if (sheet.nrows,sheet.ncols)!=(24983,101): raise ValueError('shape')
# Official dense gauge set, zero-based index.
gauge=[i-1 for i in (5,7,8,13,15,16,17,18,19,20)]
other=[i for i in range(100) if i not in gauge]
rows=[]; total_ratings=0
for ix in range(sheet.nrows):
    raw=sheet.row_values(ix); r=raw[1:]
    count=sum(v!=99 for v in r); total_ratings+=count
    if count!=int(raw[0]) or any(v!=99 and not -10<=v<=10 for v in r): raise ValueError('schema')
    if all(r[j]!=99 for j in gauge) and any(r[j]!=99 for j in other): rows.append(r)
rng=random.Random(95); rng.shuffle(rows)
ntrain=int(.8*len(rows)); train=rows[:ntrain]; test=rows[ntrain:]
sums=[0.]*100; counts=[0]*100
for r in train:
    for j,v in enumerate(r):
        if v!=99: sums[j]+=v; counts[j]+=1
mu=[s/c for s,c in zip(sums,counts)]
global_mu=sum(sums[j] for j in other)/sum(counts[j] for j in other)
def bias(r): return sum(r[j]-mu[j] for j in gauge)/(len(gauge)+5)
def cluster(r):
    b=bias(r)
    return tuple(int(r[j]-mu[j]-b>0) for j in gauge[:4])
# Fit cluster residuals only on train people. 50 pseudo-observations shrink toward zero.
cs=collections.defaultdict(lambda:[0.]*100); cn=collections.defaultdict(lambda:[0]*100)
for r in train:
    k=cluster(r); b=bias(r)
    for j in other:
        if r[j]!=99: cs[k][j]+=r[j]-mu[j]-b; cn[k][j]+=1
def clip(v): return max(-10.,min(10.,v))
names=['global','item','item_user_bias','gauge_cluster']
errors=[]; micro=[0.]*4; ntest=0
wins=collections.Counter()
for r in test:
    k=cluster(r); b=bias(r); err=[0.]*4; n=0
    for j in other:
        y=r[j]
        if y==99: continue
        preds=[global_mu,mu[j],mu[j]+b,mu[j]+b+cs[k][j]/(cn[k][j]+50)]
        for m,p in enumerate(preds): err[m]+=abs(clip(p)-y)
        n+=1
    ntest+=n
    for m,v in enumerate(err): micro[m]+=v
    e=[v/n for v in err]; errors.append(e)
    wins['cluster_better_than_item']+=int(e[3]<e[1]); wins['cluster_better_than_bias']+=int(e[3]<e[2])
macro=[statistics.mean(e[m] for e in errors) for m in range(4)]
diff=[e[3]-e[1] for e in errors]; diff2=[e[3]-e[2] for e in errors]
# paired participant bootstrap, fixed seed, two contrasts.
def boot_ci(d):
    rr=random.Random(9501); n=len(d)
    b=sorted(sum(rr.choices(d,k=n))/n for _ in range(2000))
    return [b[49],b[1949]]
out={'source_sha256':digest,'raw_users':sheet.nrows,'raw_ratings':total_ratings,'eligible_users':len(rows),'train_users':len(train),'test_users':len(test),'test_ratings':ntest,'gauge_count':len(gauge),'clusters':len(cs),'macro_mae':dict(zip(names,macro)),'micro_mae':dict(zip(names,[x/ntest for x in micro])),'cluster_minus_item_ci95':boot_ci(diff),'cluster_minus_bias_ci95':boot_ci(diff2),'cluster_better_than_item_users':wins['cluster_better_than_item'],'cluster_better_than_bias_users':wins['cluster_better_than_bias'],'seed':95,'bootstrap_draws':2000,'xlrd':xlrd.__version__}
print(json.dumps(out,sort_keys=True))
