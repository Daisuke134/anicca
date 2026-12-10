"""Candidate wrapper for existing Manager distribution builder; keep all data local."""
import sys,json,hashlib,collections,os
from pathlib import Path
import pyarrow.parquet as pq
import pandas as pd
sys.path.insert(0,str(Path.cwd()/'contamination'))
from gate import source_split,verify_contributors,require
from upstream_builder import to_row
from twin_2k_500_env.conversion import canonical_pid,dumps
from twin_2k_500_env.single_question import QUESTION_MARKER
from twin_2k_500_env.grading import grade_response
os.umask(0o077)
root=Path.cwd(); out=root/'posttrain'; m=json.load(open('manifest.json'))
_,splits=source_split(root)
sha=lambda x:hashlib.sha256(x.encode()).hexdigest()
file_sha=lambda p:hashlib.file_digest(open(p,'rb'),'sha256').hexdigest()
files={x['path']:x['sha256'] for x in m['files']}
prev=Path('/tmp/anicca-twin.bn9Gty')
hist=pd.read_csv(prev/'history.csv').set_index('pid')
cat={q['QuestionID']:q for q in json.load(open(prev/'catalog.json'))}
features=['QID224','QID226','QID227','QID228']
def history(pid):
    a=[]
    for k in features:
        q=cat[k];v=hist.loc[int(pid),k];opts=q.get('Options',[])
        if pd.notna(v) and float(v).is_integer() and 1<=int(v)<=len(opts):
            a.append(q['QuestionText']+' Answer: '+opts[int(v)-1])
    return '\n'.join(a)
hcache={pid:history(pid) for pid in splits}
stats={};groups={};selected={};all_studies=set(); total=0
def save_select(row):
    k=(row['split'],row['task'],row['family'])
    selected.setdefault(k,[]).append((sha(row['id']),row))
def write(f,r):f.write(json.dumps(r,ensure_ascii=False,separators=(',',':'))+'\n')
def target_no_answers(x):
    if isinstance(x,dict):return all(k.lower()!='answers' and target_no_answers(v) for k,v in x.items())
    if isinstance(x,list):return all(target_no_answers(v) for v in x)
    return True
for side in ('train','validation','test'):
    counts=collections.Counter(); people=set(); ids=set(); g={}
    # one output per split, no shared training aggregates
    with open(out/f'individual_{side}.jsonl','w') as f:
        for path in m['configs']['single_question'][side]:
            require(file_sha(path)==files[path],'published parquet digest mismatch')
            for batch in pq.ParquetFile(path).iter_batches(columns=['pid','study','question_id','id','split','prompt','answer','scoring'],batch_size=64):
                for r in batch.to_pylist():
                    total+=1;pid=canonical_pid(r['pid']);require(splits[pid]==side==r['split'],'split mismatch')
                    q=r['question_id'];spec=json.loads(r['scoring'])[q]
                    if spec['kind']!='choice' or not 2<=spec['max']<=9:continue
                    target=json.JSONDecoder().raw_decode(r['prompt'][2]['content'].removeprefix(QUESTION_MARKER))[0]
                    if len(dumps(target))>2400:continue
                    require(target_no_answers(target),'answer key leak')
                    n=spec['max'];ans=json.loads(r['answer'])[q][spec['field']]
                    require(isinstance(ans,int) and 1<=ans<=n,'invalid answer')
                    require(r['id'] not in ids,'duplicate episode');ids.add(r['id'])
                    key=sha(dumps([r['study'],q,target]));family='wave4' if r['study']=='wave4' else 'mega'
                    prompt='Predict this person’s actual survey response. Past hypothetical economic choices:\n'+hcache[pid]+'\nQuestion and options (JSON):\n'+dumps(target)+'\nAnswer only the option position from 1 to '+str(n)+'.'
                    row=dict(id=r['id'],split=side,task='individual',family=family,study=r['study'],key=key,pid=pid,n=n,prompt=prompt,target=[float(i==ans-1) for i in range(n)])
                    write(f,row);save_select(row);counts[r['study']]+=1;people.add(pid);all_studies.add(r['study'])
                    if key not in g:g[key]=dict(study=r['study'],family=family,question=target,n=n,counts=[0]*n,pids=set())
                    v=g[key];require(pid not in v['pids'],'duplicate group contributor');v['pids'].add(pid);v['counts'][ans-1]+=1
    if side!='test':verify_contributors(people,splits,side)
    else:require(all(splits[p]=='test' for p in people),'test mismatch')
    gc=collections.Counter()
    with open(out/f'distribution_{side}.jsonl','w') as f,open(out/f'dist_{side}_sft.jsonl','w') as sft:
        for key,v in sorted(g.items()):
            n=v['n'];cnt=v['counts'];pids=v['pids'];N=sum(cnt)
            require(N==len(pids) and all(splits[p]==side for p in pids),'group lineage')
            if N<8:continue
            empirical=[c/N for c in cnt];p=[(c+1)/(N+n) for c in cnt] if side=='train' else empirical
            # reuse actual production message serializer with position-valued options
            old=to_row('twin2k' if v['family']=='wave4' else 'megastudy',key,'US adult survey participants',dumps(v['question']),[str(i+1) for i in range(n)],p)
            # six-decimal serializer may round; validate tolerance
            require(abs(sum(json.loads(old['messages'][-1]['content']).values())-1)<1e-5,'distribution sum')
            write(sft,old)
            prompt='Predict the group’s answer distribution for this survey question.\nQuestion and options (JSON):\n'+dumps(v['question'])+'\nChoose option position from 1 to '+str(n)+'.'
            row=dict(id=side+':'+key,split=side,task='distribution',family=v['family'],study=v['study'],key=key,n=n,prompt=prompt,target=p,empirical=empirical,contributors=sorted(pids),count=N)
            write(f,row);save_select(row);gc[v['study']]+=1
    stats[side]=dict(individual=sum(counts.values()),individual_people=len(people),individual_by_study=dict(counts),distribution=sum(gc.values()),distribution_by_study=dict(gc),eligible_groups=len(g),excluded_small_groups=len(g)-sum(gc.values()))
    print('BUILT',side,stats[side]['individual'],stats[side]['distribution'],flush=True)
    groups[side]=set(g)
require(total==343611,'episode coverage')
pilot=[]
for k,rs in sorted(selected.items()):
    limit={'train':16,'validation':8,'test':12}[k[0]]
    pilot.extend(r for _,r in sorted(rs,key=lambda x:x[0])[:limit])
with open(out/'pilot.jsonl','w') as f:
    for r in pilot:write(f,r)
rec=dict(env_revision='cdcf9465217d2b80aea03bb67c44d941eec6344a',builder_blob='d015213b826d76e453a41eb6fa4d92f0b83d9ea3',split_sha256=sha(json.dumps(splits,sort_keys=True,separators=(',',':'))),all_episodes_scanned=total,eligible_studies=sorted(all_studies),splits=stats,train_test_question_group_overlap=len(groups['train']&groups['test']),train_val_question_group_overlap=len(groups['train']&groups['validation']),pilot_counts={'|'.join(k):min(len(v),{'train':16,'validation':8,'test':12}[k[0]]) for k,v in selected.items()},files_sha256={p.name:file_sha(p) for p in out.glob('*.jsonl')},no_holdout_contributor_in_train=True,limitations='choice only, target JSON<=2400, 2-9 positions; private rows not exported; same questions across people allowed; not a clean base pretraining claim')
(out/'build_receipt.json').write_text(json.dumps(rec,indent=2)+'\n')
print('RECEIPT',json.dumps(rec),flush=True)
