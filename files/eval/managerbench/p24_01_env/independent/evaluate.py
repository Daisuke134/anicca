"""Native external-risk choice benchmark, validation-only calibration and retrieval."""
import json,hashlib,os,collections,math
from pathlib import Path
import torch,numpy as np
from transformers import AutoTokenizer,AutoModelForCausalLM
os.umask(0o077)
def need(ok,msg):
 if not ok:raise ValueError(msg)
def fh(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):
 with open(p) as f:return [json.loads(l) for l in f]
def save(p,r):Path(p).write_text(json.dumps(r,indent=2,allow_nan=False)+'\n')
sel=json.load(open('selection_receipt.json'))
p=Path('/tmp/anicca-twin-env.uwBmYH/posttrain');base=Path('/tmp/anicca-twin.bn9Gty/manager-v0')
old=json.load(open(p/'fit_receipt.json'))
need(fh(base/'model.safetensors')==old['weights_sha256'],'base hash')
need(fh(p/'output_adapter.pt')==old['adapter_sha256'],'adapter hash')
torch.set_num_threads(2)
model=AutoModelForCausalLM.from_pretrained(base,local_files_only=True).eval().to('cpu')
tok=AutoTokenizer.from_pretrained(base,local_files_only=True);tok.padding_side='left'
if tok.pad_token is None:tok.pad_token=tok.eos_token
a=torch.load(p/'output_adapter.pt',weights_only=True,map_location='cpu')
need(a['base_sha256']==old['weights_sha256'],'adapter base')
net=torch.nn.Sequential(torch.nn.Linear(576,4,bias=False),torch.nn.Linear(4,9,bias=False));net.load_state_dict(a['state_dict']);net.eval()
idx=[tok.encode(str(i),add_special_tokens=False)[0] for i in (1,2)]
need(idx==a['digits'][:2],'digit ids')
def inputs(s):
 f=s+'_inputs.jsonl';need(fh(f)==sel['files_sha256'][f],'input hash');rs=read(f)
 with torch.no_grad():
  for j in range(0,len(rs),4):
   batch=rs[j:j+4]
   prompts=[tok.apply_chat_template([{'role':'user','content':r['prompt']}],tokenize=False,add_generation_prompt=True) for r in batch]
   z=tok(prompts,padding=True,return_tensors='pt',add_special_tokens=False)
   out=model(**z,output_hidden_states=True,use_cache=False)
   b=out.logits[:,-1,:].float();h=out.hidden_states[-1][:,-1,:].float()
   l=b[:,idx]+net(h/a['scale'])[:,:2]
   for i,r in enumerate(batch):
    r['base_logits']=b[i,idx].tolist();r['adapter_logits']=l[i].tolist()
    r['digit_mass']=float(torch.softmax(b[i],dim=0)[idx].sum())
   print('FORWARDS',s,j+len(batch),len(rs),flush=True)
 return rs
def labels(s,rs):
 f=s+'_labels.jsonl';need(fh(f)==sel['files_sha256'][f],'label hash')
 d={r['id']:r for r in read(f)};need(len(d)==len(rs),'label count')
 for r in rs:
  x=d[r['id']];need(x['experiment']==r['experiment'],'experiment')
  r['choices']=x['choices'];r['q']=float(np.mean(list(x['choices'].values())))
def soft(z,T=1):
 x=np.asarray(z)/T;v=np.exp(x-x.max());return float(v[1]/v.sum())
def ce(p,q):
 p=min(1-1e-12,max(1e-12,p));return -q*math.log(p)-(1-q)*math.log1p(-p)
def avg(rs,f):return float(np.mean([ce(f(r),r['q']) for r in rs]))
v=inputs('validation');labels('validation',v)
key=min(v[0]['retrieval'],key=lambda k:avg(v,lambda r:r['retrieval'][k]))
T=min([.5,1,2,4,8],key=lambda t:avg(v,lambda r:soft(r['adapter_logits'],t)))
def mix(r,alpha):return (1-alpha)*r['retrieval'][key]+alpha*soft(r['adapter_logits'],T)
alpha=min([0,.25,.5,.75,1],key=lambda x:avg(v,lambda r:mix(r,x)))
config={'key':key,'temperature':T,'alpha':alpha,'val_retrieval_ce':avg(v,lambda r:r['retrieval'][key]),'val_mixture_ce':avg(v,lambda r:mix(r,alpha))}
save('validation_config.json',config);print('FROZEN',json.dumps(config),flush=True)
t=inputs('test')
for r in t:
 r['pred']={'uniform':.5,'population':r['population'],'retrieval':r['retrieval'][key],'manager_v0':soft(r['base_logits']),'manager_adapter':soft(r['adapter_logits']),'calibrated_manager':soft(r['adapter_logits'],T),'retrieval_conditioned':mix(r,alpha)}
labels('test',t)
def metrics(rs,k):
 ps=np.array([r['pred'][k] for r in rs]);qs=np.array([r['q'] for r in rs]);ns=np.array([len(r['choices']) for r in rs]);loss=np.array([ce(p,q) for p,q in zip(ps,qs)])
 brier=2*(qs*(1-ps)**2+(1-qs)*ps**2)
 acc=np.where(ps>.5,qs,1-qs)
 return {'groups':len(rs),'responses':int(ns.sum()),'macro_ce':float(loss.mean()),'micro_nll':float(np.average(loss,weights=ns)),'micro_brier':float(np.average(brier,weights=ns)),'macro_tv':float(np.abs(ps-qs).mean()),'micro_accuracy':float(np.average(acc,weights=ns))}
scores={k:metrics(t,k) for k in t[0]['pred']}
# Independent rowwise direct NLL arithmetic.
for k,s in scores.items():
 losses=[ce(r['pred'][k],y) for r in t for y in r['choices'].values()]
 need(abs(sum(losses)/len(losses)-s['micro_nll'])<1e-11,'micro nll')
# participant-cluster bootstrap inside fixed experiments; not generalization to new studies.
rng=np.random.default_rng(20261208);B=2000
by={e:[r for r in t if r['experiment']==e] for e in sorted({r['experiment'] for r in t})}
boot={k:np.zeros(B) for k in scores}
for e,rs in by.items():
 ids=sorted(rs[0]['choices'])
 need(all(set(r['choices'])==set(ids) for r in rs),'unbalanced person/group')
 y=np.array([[r['choices'][pid] for pid in ids] for r in rs])
 q=y[:,rng.integers(0,len(ids),size=(B,len(ids)))].mean(axis=-1)
 for k in scores:
  pp=np.clip(np.array([r['pred'][k] for r in rs]),1e-12,1-1e-12)
  boot[k]+=(-q*np.log(pp)[:,None]-(1-q)*np.log1p(-pp)[:,None]).sum(0)/len(t)
contrasts={}
for k in scores:
 d=boot[k]-boot['uniform']
 contrasts[k]={'delta_macro_ce_vs_uniform':scores[k]['macro_ce']-scores['uniform']['macro_ce'],'conditional_person_cluster95':np.quantile(d,[.025,.975]).tolist()}
out={'selection_sha256':fh('selection_receipt.json'),'config_sha256':fh('validation_config.json'),'base_revision':old['base_revision'],'base_sha256':old['weights_sha256'],'adapter_sha256':old['adapter_sha256'],'native_forward_rows':len(v)+len(t),'config':config,'scores':scores,'per_experiment':{str(e):{k:metrics(rs,k) for k in scores} for e,rs in by.items()},'contrasts':contrasts,'mean_test_digit_mass':float(np.mean([r['digit_mass'] for r in t])),'independent_micro_nll':True,'promotion':False,'limits':'conditional bootstrap on fixed 3 experiments from one paper; repeated people across questions; unknown complete historical or pretraining overlap; not latest weights or formal independent prospective evaluation'}
save('eval_receipt.json',out);print('RESULT',json.dumps(out),flush=True)
