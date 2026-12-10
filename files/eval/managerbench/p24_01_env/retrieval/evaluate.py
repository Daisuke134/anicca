"""Frozen native Manager v0 + saved output adapter; fit retrieval and stacking on validation only."""
import json,hashlib,os,itertools
from pathlib import Path
import numpy as np, torch
from transformers import AutoTokenizer,AutoModelForCausalLM
os.umask(0o077)
o=Path('retrieval');p=Path('posttrain');base=Path('/tmp/anicca-twin.bn9Gty/manager-v0')
def need(ok,msg):
 if not ok:raise ValueError(msg)
def fh(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):
 with open(p) as f:return [json.loads(l) for l in f]
def save(p,r):p.write_text(json.dumps(r,indent=2,allow_nan=False)+'\n')
sel=json.load(open(o/'selection_receipt.json'));old=json.load(open(p/'fit_receipt.json'))
need(fh(base/'model.safetensors')==old['weights_sha256'],'base hash')
need(fh(p/'output_adapter.pt')==old['adapter_sha256'],'adapter hash')
torch.set_num_threads(2)
model=AutoModelForCausalLM.from_pretrained(base,local_files_only=True).eval().to('cpu')
tok=AutoTokenizer.from_pretrained(base,local_files_only=True);tok.padding_side='left'
if tok.pad_token is None:tok.pad_token=tok.eos_token
a=torch.load(p/'output_adapter.pt',weights_only=True,map_location='cpu')
need(a['base_sha256']==old['weights_sha256'],'adapter base')
net=torch.nn.Sequential(torch.nn.Linear(576,4,bias=False),torch.nn.Linear(4,9,bias=False));net.load_state_dict(a['state_dict']);net.eval()
digits=[tok.encode(str(i),add_special_tokens=False) for i in range(1,10)]
need(all(len(v)==1 for v in digits) and [v[0] for v in digits]==a['digits'],'digits')
idx=a['digits']
def infer(s):
 f=o/f'{s}_inputs.jsonl';need(fh(f)==sel['files_sha256'][f.name],'input hash');rs=read(f)
 with torch.no_grad():
  for j in range(0,len(rs),4):
   chunk=rs[j:j+4];prompts=[tok.apply_chat_template([{'role':'user','content':r['prompt']}],tokenize=False,add_generation_prompt=True) for r in chunk]
   z=tok(prompts,padding=True,return_tensors='pt',add_special_tokens=False)
   out=model(**z,output_hidden_states=True,use_cache=False)
   b=out.logits[:,-1,:].float();h=out.hidden_states[-1][:,-1,:].float();l=b[:,idx]+net(h/a['scale'])
   for i,r in enumerate(chunk):
    n=r['n'];r['base']=b[i,idx[:n]].tolist();r['adapter']=l[i,:n].tolist();r['digit_mass']=float(torch.softmax(b[i],dim=0)[idx[:n]].sum())
   print('FORWARDS',s,j+len(chunk),len(rs),flush=True)
 return rs
def target(s,rs):
 f=o/f'{s}_labels.jsonl';need(fh(f)==sel['files_sha256'][f.name],'label hash')
 d={r['id']:r['target'] for r in read(f)};need(len(d)==len(rs),'labels')
 for r in rs:r['y']=np.array(d[r['id']],float);need(r['y'].sum()==1 and len(r['y'])==r['n'],'onehot')
def soft(z,T=1):
 z=np.array(z)/T;v=np.exp(z-z.max());return v/v.sum()
def loss(p,y):return float(-np.dot(y,np.log(np.maximum(p,1e-12))))
def mean(rs,f):return float(np.mean([loss(f(r),r['y']) for r in rs]))
v=infer('validation');target('validation',v)
keys=list(v[0]['retrieval'])
key=min(keys,key=lambda k:mean(v,lambda r:np.array(r['retrieval'][k])))
T=min([.5,1,2,4,8],key=lambda t:mean(v,lambda r:soft(r['adapter'],t)))
def mixture(r,alpha):return (1-alpha)*np.array(r['retrieval'][key])+alpha*soft(r['adapter'],T)
alpha=min([0,.25,.5,.75,1],key=lambda a:mean(v,lambda r:mixture(r,a)))
config={'retrieval_key':key,'T':T,'alpha':alpha,'validation_retrieval_nll':mean(v,lambda r:np.array(r['retrieval'][key])),'validation_mixture_nll':mean(v,lambda r:mixture(r,alpha))}
save(o/'validation_config.json',config);print('FROZEN',json.dumps(config),flush=True)
t=infer('test')
def preds(r):return {'uniform':np.full(r['n'],1/r['n']),'population':np.array(r['population']),'retrieval':np.array(r['retrieval'][key]),'manager_v0':soft(r['base']),'manager_adapter':soft(r['adapter']),'calibrated_manager':soft(r['adapter'],T),'retrieval_conditioned':mixture(r,alpha)}
for r in t:r['pred']=preds(r)
target('test',t)
def metrics(rs,k):
 ps=[r['pred'][k] for r in rs];ys=[r['y'] for r in rs]
 correct=np.array([p.argmax()==y.argmax() for p,y in zip(ps,ys)],float);conf=np.array([p.max() for p in ps]);bins=np.minimum((conf*5).astype(int),4)
 return {'n':len(rs),'nll':float(np.mean([loss(p,y) for p,y in zip(ps,ys)])),'accuracy':float(correct.mean()),'brier':float(np.mean([((p-y)**2).sum() for p,y in zip(ps,ys)])),'ece5':float(sum((bins==i).sum()*abs(conf[bins==i].mean()-correct[bins==i].mean()) for i in range(5) if (bins==i).any())/len(rs))}
scores={k:metrics(t,k) for k in t[0]['pred']};families=sorted({r['family'] for r in t})
macro={k:float(np.mean([metrics([r for r in t if r['family']==f],k)['nll'] for f in families])) for k in scores}
# Separate scorer check: direct true-label probability log, using Python math.
import math
for k in scores:
 independent=sum(-math.log(max(1e-12,float(r['pred'][k][int(np.argmax(r['y']))]))) for r in t)/len(t)
 need(abs(independent-scores[k]['nll'])<1e-12,'NLL arithmetic')
rec={'selection_sha256':fh(o/'selection_receipt.json'),'config_sha256':fh(o/'validation_config.json'),'base_revision':old['base_revision'],'base_sha256':old['weights_sha256'],'adapter_sha256':old['adapter_sha256'],'native_forward_rows':len(v)+len(t),'config':config,'scores':scores,'family_macro_nll':macro,'test_families':len(families),'mean_test_digit_mass':float(np.mean([r['digit_mass'] for r in t])),'independent_nll_arithmetic':True,'promotion':False,'limits':'one family per split, four people each, no meaningful independent question-family CI; descriptive only, not globally unused participants, no new weights or full official benchmark; unknown base contamination and semantic overlap'}
save(o/'eval_receipt.json',rec);print('RESULT',json.dumps(rec),flush=True)
