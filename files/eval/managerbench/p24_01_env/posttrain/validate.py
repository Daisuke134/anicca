"""Independent reread of emitted rows and distributions; aggregate evidence only."""
import sys,json,hashlib,collections,math
from pathlib import Path
sys.path.insert(0,str(Path.cwd()/'contamination'))
from gate import source_split,require
# exact existing manager_simbench_job.py validator, blob c6158239bbe15cac42dadf7687ec42ee5f4c44bb
def validate_dist_row(row):
    msgs = row["messages"]
    if len(msgs) != 3 or msgs[2]["role"] != "assistant":
        return False
    try:
        obj = json.loads(msgs[2]["content"])
    except (ValueError, TypeError):
        return False
    if not isinstance(obj, dict) or len(obj) < 2:
        return False
    vals = list(obj.values())
    if not all(isinstance(v, (int, float)) and math.isfinite(v) and v >= 0 for v in vals):
        return False
    return abs(sum(vals) - 1.0) < 0.02
out=Path('posttrain')
_,splits=source_split('.')
rec=json.load(open(out/'build_receipt.json'))
for f,h in rec['files_sha256'].items():require(hashlib.file_digest(open(out/f,'rb'),'sha256').hexdigest()==h,'file hash')
def rows(name):
    with open(out/name) as f:
        for l in f:yield json.loads(l)
counts={}
for side in ['train','validation','test']:
    g={}; people=set(); n=0
    for r in rows(f'individual_{side}.jsonl'):
        require(r['split']==side==splits[r['pid']],'individual split')
        require(len(r['target'])==r['n'] and r['target'].count(1.)==1 and sum(r['target'])==1,'onehot')
        k=r['key'];v=g.setdefault(k,([0]*r['n'],set()))
        require(r['pid'] not in v[1],'duplicate contributor')
        v[0][r['target'].index(1.)]+=1;v[1].add(r['pid']);people.add(r['pid']);n+=1
    expected={k for k,v in g.items() if len(v[1])>=8}; seen=set()
    for r in rows(f'distribution_{side}.jsonl'):
        k=r['key']; c,ps=g[k];N=sum(c);K=len(c)
        require(k not in seen and set(r['contributors'])==ps and r['count']==N and N>=8,'lineage')
        q=[(x+1)/(N+K) if side=='train' else x/N for x in c]
        require(all(abs(x-y)<1e-12 for x,y in zip(q,r['target'])),'independent target arithmetic')
        seen.add(k)
    require(seen==expected,'coverage')
    compat=sum(validate_dist_row(r) for r in rows(f'dist_{side}_sft.jsonl'))
    require(compat==len(seen)==rec['splits'][side]['distribution'],'trainer compatibility')
    counts[side]={'individual':n,'people':len(people),'distribution_recomputed':len(seen),'existing_validator_pass':compat}
result={'counts':counts,'file_hashes_verified':len(rec['files_sha256']),'all_actual_contributors_same_split':True,'target_arithmetic_recomputed':True,'validator_source_blob':'c6158239bbe15cac42dadf7687ec42ee5f4c44bb'}
(out/'validation_receipt.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result),flush=True)
