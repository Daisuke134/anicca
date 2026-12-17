"""GTM02 exploratory replay, standard-library only.
Run: python3 replay.py /path/to/HeartStepsV1/data_files/suggestions.csv
Source commit 3016391de426116bdef41880d72bc8cd4b9b2477 (CC BY 4.0).
No raw rows exported; no neural model or live action.
"""
import csv, collections, hashlib, json, math, random, statistics, sys
from pathlib import Path
p=Path(sys.argv[1])
digest=hashlib.sha256(p.read_bytes()).hexdigest()
if digest!='60ee7896183d7084a084f9a6e8ef2d0afea2e7fecdb41d6b15382ce1745c5ddb':
    raise ValueError('unexpected source hash')
raw=list(csv.DictReader(p.open()))
if len(raw)!=8274 or len({(r['user.index'],r['decision.index']) for r in raw})!=8274: raise ValueError('grain')
def mean(x): return statistics.mean(x)
def eligible(r): return r['avail']=='True' and r['is.randomized'] in ('True','False')
groups=collections.defaultdict(list)
for r in raw:
    if eligible(r):
        a=int(r['is.randomized']=='True')
        y=float(r['jbsteps30']) if r['jbsteps30'] else None
        pre=float(r['jbsteps30pre']) if r['jbsteps30pre'] else None
        groups[r['user.index']].append((float(r['decision.index']),a,y,pre,int(r['send']=='True')))
for g in groups.values(): g.sort()
# First half of each person's eligible decision points for training; later half untouched.
train=[(u,*r) for u,g in groups.items() for r in g[:len(g)//2] if r[2] is not None]
test=[(u,*r) for u,g in groups.items() for r in g[len(g)//2:] if r[2] is not None]
def key(pre): return 'missing' if pre is None else ('zero' if pre==0 else 'positive')
# Predict any recorded steps under observed randomized assignment, not individual treatment effect.
global_p=mean([int(r[3]>0) for r in train])
def fit(mode):
    counts=collections.defaultdict(lambda:[0,0])
    def k(r):
        return (r[2],key(r[4])) if mode=='context' else (r[0],r[2],key(r[4]))
    for r in train:
        z=counts[k(r)]; z[0]+=int(r[3]>0);z[1]+=1
    return lambda r:(counts[k(r)][0]+20*global_p)/(counts[k(r)][1]+20)
preds={'global':lambda r:global_p,'context':fit('context'),'personal':fit('personal')}
brier={k:mean([(fn(r)-int(r[3]>0))**2 for r in test]) for k,fn in preds.items()}
# Within-participant randomized intention-to-treat contrast. Complete-case and missing-as-zero sensitivity.
def contrast(rows,zero=False):
    arms=[[r[2] if r[2] is not None else 0 for r in rows if r[1]==a and (zero or r[2] is not None)] for a in (0,1)]
    return {'n':[len(x) for x in arms],'mean':[mean(x) for x in arms],'difference':mean(arms[1])-mean(arms[0])}
allrows=[r for g in groups.values() for r in g]
early=[r for g in groups.values() for r in g[:len(g)//2]]
late=[r for g in groups.values() for r in g[len(g)//2:]]
# Fixed-person shrinkage policy learned on early complete cases; evaluation late complete cases.
# 10 steps is fictional burden proxy, not measured burden; p=.6 nominal randomized assignment.
def ipw(a,y): return a*y/.6-(1-a)*y/.4
global_tau=mean([ipw(r[2],r[3]) for r in train])
stats=collections.defaultdict(list)
for r in train: stats[r[0]].append(ipw(r[2],r[3]))
policy={u:int((sum(v)+20*global_tau)/(len(v)+20)>10) for u,v in stats.items()}
def allowed(optin,available,stop,proposal): return int(bool(optin and available and not stop and proposal))
guards=sum(allowed(o,v,s,1)==int(o and v and not s) for o in (False,True) for v in (False,True) for s in (False,True))
scores=collections.defaultdict(list)
for r in test:
    u,_,a,y,pre,send=r
    scores[u].append((ipw(a,y)-10,policy.get(u,0)*(ipw(a,y)-10)))
# Paired person-cluster bootstrap for policy vs always-send (difference in incremental value).
agg=[(len(v),sum(x[0] for x in v),sum(x[1] for x in v)) for v in scores.values()]
def values(a):
    n=sum(x[0] for x in a)
    return [sum(x[i] for x in a)/n for i in (1,2)]
rng=random.Random(94)
boot=[]
for _ in range(2000):
    v=values(rng.choices(agg,k=len(agg)));boot.append(v[1]-v[0])
boot.sort()
out={'source_sha256':digest,'raw':len(raw),'people':len(groups),'eligible':len(allrows),'assignment_delivery_mismatch':sum(r[1]!=r[4] for r in allrows),'missing_outcomes':sum(r[2] is None for r in allrows),'train_complete':len(train),'test_complete':len(test),'test_people':len(scores),'brier':brier,'itt_complete':contrast(allrows),'itt_missing_zero':contrast(allrows,True),'early_complete':contrast(early),'late_complete':contrast(late),'policy_people_send':sum(policy.values()),'policy_test_send_rate':mean([policy.get(r[0],0) for r in test]),'net_increment_vs_never':[0,*values(agg)],'personal_minus_always_ci95':[boot[49],boot[1949]],'guard_checks':[guards,8],'bootstrap':2000,'seed':94}
print(json.dumps(out,sort_keys=True))
