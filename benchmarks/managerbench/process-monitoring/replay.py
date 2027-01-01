"""BPI Challenge 2012, research-only aggregate predictive monitoring diagnostic.
Van Dongen (2012), doi:10.4121/uuid:3926db30-f712-4394-aebc-75976070e91f.
Use official XES download; do not redistribute records. No individual employee/loan decisions.
Usage: python3 replay.py bpi.xes.gz
"""
import gzip, csv, hashlib, json, random, statistics, sys
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path
from collections import Counter, defaultdict
p=Path(sys.argv[1]); sha=hashlib.sha256(p.read_bytes()).hexdigest()
if sha!='5cd9cc16b9bcb20bd4aae45666a5d87479ddbf47e6371618b6ad217174cecdf3': raise ValueError('source hash')
def attrs(e): return {x.get('key'):x.get('value') for x in e if x.get('key')}
cases=[]; raw_events=0; ties=0; order_inversions=0
with gzip.open(p,'rb') as f:
 for _,el in ET.iterparse(f,events=('end',)):
    if el.tag.rsplit('}',1)[-1]!='trace': continue
    ev=[]
    for e in el:
        if e.tag.rsplit('}',1)[-1]!='event': continue
        a=attrs(e); t=datetime.fromisoformat(a['time:timestamp']).timestamp()
        ev.append((t,a['concept:name']+'|'+a['lifecycle:transition']))
    raw_events+=len(ev); order_inversions+=sum(a[0]>b[0] for a,b in zip(ev,ev[1:]))
    ev.sort(key=lambda x:x[0]); ties+=sum(a[0]==b[0] for a,b in zip(ev,ev[1:]))
    if ev: cases.append(ev)
    el.clear()
if len(cases)!=13087 or raw_events!=262200: raise ValueError('unexpected log shape')
# strict disjoint calendar boundary; only finished observed traces before cutoff train.
starts=sorted(c[0][0] for c in cases)
cutoff=starts[int(.8*len(starts))]
train=[c for c in cases if c[-1][0]<cutoff]
test=[c for c in cases if c[0][0]>=cutoff]
purged=len(cases)-len(train)-len(test)
if not train or not test or max(c[-1][0] for c in train)>=min(c[0][0] for c in test): raise ValueError('temporal separation')
def examples(cs,k):
    return [(tuple(a for _,a in c[:k]),c[k][1],(c[-1][0]-c[k-1][0])/3600) for c in cs if len(c)>k]
def mode(c): return min(c,key=lambda a:(-c[a],a))
def score(k):
    tr=examples(train,k); te=examples(test,k)
    glob=Counter(y for x,y,t in tr); duration=statistics.median(t for x,y,t in tr)
    next1=defaultdict(Counter); next2=defaultdict(Counter); rem1=defaultdict(list); rem2=defaultdict(list)
    for x,y,t in tr:
        next1[x[-1]][y]+=1; next2[x[-2:]][y]+=1; rem1[x[-1]].append(t); rem2[x[-2:]].append(t)
    names=['global','last_event','last_two_backoff']; correct=[0]*3; errs=[[],[],[]]; diff=[]; diffa=[]
    for x,y,t in te:
        c1=next1.get(x[-1],glob); c2=next2.get(x[-2:],c1)
        r1=rem1.get(x[-1]); r2=rem2.get(x[-2:])
        m1=statistics.median(r1) if r1 else duration
        m2=statistics.median(r2) if r2 and len(r2)>=10 else m1
        ps=[mode(glob),mode(c1),mode(c2) if sum(c2.values())>=10 else mode(c1)]
        es=[abs(v-t) for v in (duration,m1,m2)]
        for j in range(3): correct[j]+=int(ps[j]==y); errs[j].append(es[j])
        diff.append(es[2]-es[0]); diffa.append(int(ps[2]==y)-int(ps[0]==y))
    def ci(d):
        r=random.Random(100+k); b=sorted(sum(r.choices(d,k=len(d)))/len(d) for _ in range(2000))
        return [b[49],b[1949]]
    return {'train_n':len(tr),'test_n':len(te),'accuracy':dict(zip(names,[n/len(te) for n in correct])),'remaining_hours_mae':dict(zip(names,[statistics.mean(e) for e in errs])),'accuracy_diff_ci95':ci(diffa),'mae_diff_ci95':ci(diff),'bootstrap_draws':2000,'unseen_next_activity_count':sum(y not in glob for x,y,t in te)}
out={'source_sha256':sha,'cases':len(cases),'events':raw_events,'adjacent_timestamp_ties':ties,'order_inversions':order_inversions,'train_cases':len(train),'test_cases':len(test),'purged_overlap':purged,'cutoff_utc':datetime.utcfromtimestamp(cutoff).isoformat()+'Z','prefix3':score(3),'prefix5':score(5),'scope':'last recorded event, not verified business completion; fixed one prediction per eligible case per prefix; conditional case bootstrap; no customer attributes or resources used'}
print(json.dumps(out,sort_keys=True))
