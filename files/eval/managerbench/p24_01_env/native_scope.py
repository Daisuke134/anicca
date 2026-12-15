"""Scoped v0 regression; not latest or official full 88-question evaluation."""
import json,sys,hashlib
from pathlib import Path
from collections import Counter
import pandas as pd, numpy as np, torch
from transformers import AutoModelForCausalLM,AutoTokenizer
sys.path.insert(0,str(Path.cwd()/'venv/lib/python3.12/site-packages'))
import pyarrow.parquet as pq
from twin_2k_500_env.grading import grade_response
from twin_2k_500_env.conversion import dumps
from twin_2k_500_env.single_question import QUESTION_MARKER
m=json.load(open('manifest.json'))
prev=Path('/tmp/anicca-twin.bn9Gty')
history=pd.read_csv(prev/'history.csv').set_index('pid')
cat={q['QuestionID']:q for q in json.load(open(prev/'catalog.json'))}
features=['QID224','QID226','QID227','QID228']
def hist(pid):
    parts=[]
    for k in features:
        q=cat[k];v=history.loc[int(pid),k];opts=q.get('Options',[])
        if pd.notna(v) and float(v).is_integer() and 1<=int(v)<=len(opts):
            parts.append(q['QuestionText']+' Answer: '+opts[int(v)-1])
    return '\n'.join(parts)
def require(ok,msg):
    if not ok: raise ValueError(msg)
# Select first eligible question by manifest order, no gold-based selection.
selected={}
for p in m['configs']['single_question']['test']:
    study=p.split('/')[-2]
    if study in selected: continue
    for b in pq.ParquetFile(p).iter_batches(batch_size=32):
        for row in b.to_pylist():
            s=json.loads(row['scoring']);q=next(iter(s));spec=s[q]
            if spec['kind']!='choice' or not 2<=spec['max']<=9: continue
            target=json.JSONDecoder().raw_decode(row['prompt'][2]['content'].removeprefix(QUESTION_MARKER))[0]
            if len(dumps(target))>2400:continue
            require(all('Answers' not in z for z in target),'answer key leak')
            selected[study]=(row,q,spec,target);break
        if study in selected:break
require(len(selected)>0,'no eligible')
cases=list(selected.values())
pids=sorted({str(x[0]['pid']) for x in cases})
# Donor must be a different held person, deterministic cyclic permutation.
test_ids=sorted({str(x['pid']) for p in m['configs']['default']['test'] for b in pq.ParquetFile(p).iter_batches(columns=['pid']) for x in b.to_pylist()})
donor={p:test_ids[(test_ids.index(p)+1)%len(test_ids)] for p in pids}
rows=[]
for row,q,spec,target in cases:
    pid=str(row['pid'])
    for mode,context in [('own',hist(pid)),('donor',hist(donor[pid])),('none','No history available.')]:
        prompt='Predict the participant’s response, not the objectively correct answer. Past hypothetical economic choices:\n'+context+'\nNew survey question and options (JSON):\n'+dumps(target)+'\nAnswer only the option position from 1 to '+str(spec['max'])+'.'
        rows.append((row,q,spec,mode,prompt))
tok=AutoTokenizer.from_pretrained(prev/'manager-v0',local_files_only=True);tok.padding_side='left'
if tok.pad_token is None:tok.pad_token=tok.eos_token
torch.set_num_threads(2)
model=AutoModelForCausalLM.from_pretrained(prev/'manager-v0',local_files_only=True).eval().to('cpu')
digits=[tok.encode(str(k),add_special_tokens=False) for k in range(1,10)]
require(all(len(x)==1 for x in digits),'digit tokenization')
agg={k:[] for k in ['own','donor','none']};study_rows={}
with torch.no_grad():
 for start in range(0,len(rows),3):
    chunk=rows[start:start+3]
    prompts=[tok.apply_chat_template([{'role':'user','content':r[4]}],tokenize=False,add_generation_prompt=True) for r in chunk]
    z=tok(prompts,padding=True,return_tensors='pt',add_special_tokens=False)
    l=model(**z).logits[:,-1,:].float()
    for i,(row,q,spec,mode,_) in enumerate(chunk):
        n=spec['max'];idx=[a[0] for a in digits[:n]]; p=torch.softmax(l[i,idx],dim=0).numpy();gold=int(json.loads(row['answer'])[q][spec['field']]);prediction=int(np.argmax(p))+1
        grade=grade_response(dumps({q:{spec['field']:prediction}}),row['answer'],row['scoring'])['reward']
        require(grade==int(prediction==gold),'native scorer mismatch')
        a={'accuracy':grade,'nll':float(-np.log(max(1e-12,p[gold-1]))),'uniform_nll':float(np.log(n)),'brier':float(np.sum((p-np.eye(n)[gold-1])**2)),'digit_mass':float(torch.softmax(l[i],dim=0)[idx].sum()),'confidence':float(p.max())}
        agg[mode].append(a);study_rows.setdefault(row['study'],{})[mode]=a
    print('PROGRESS',start+len(chunk),len(rows),flush=True)
def summary(a):
    out={k:float(np.mean([x[k] for x in a])) for k in ['accuracy','nll','uniform_nll','brier','digit_mass']}
    out['n']=len(a);out['ece5']=sum(len(b)*abs(np.mean([x['confidence'] for x in b])-np.mean([x['accuracy'] for x in b])) for k in range(5) if (b:=[x for x in a if min(4,int(x['confidence']*5))==k]))/len(a)
    return out
result={'model':'Manager v0','model_revision':'757102ac1e0f9d2eff7f42bb45c249e4aedee744','weights_sha256':hashlib.sha256((prev/'manager-v0/model.safetensors').read_bytes()).hexdigest(),'env_revision':'cdcf9465217d2b80aea03bb67c44d941eec6344a','studies':list(selected),'unique_people':len(pids),'forwards':len(rows),'scores':{k:summary(a) for k,a in agg.items()},'per_study':study_rows,'excluded_reference_only':'idea_generation','limits':'one first eligible categorical item per study; four non-target economic history items only; no full persona, no latest model, no full 88-item evaluation, no independent cohort or promotion'}
Path('native_scope_receipt.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
print('SUMMARY',json.dumps({k:v for k,v in result.items() if k!='per_study'}),flush=True)
