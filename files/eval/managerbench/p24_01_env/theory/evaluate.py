"""Frozen native Manager with development-selected cognitive expert; external scoring once."""
import json,hashlib,os,math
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
sel=json.load(open('selection_receipt.json'));th=json.load(open('theory_receipt.json'))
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
digits=[tok.encode(str(i),add_special_tokens=False) for i in (1,2)]
need(all(len(x)==1 for x in digits) and [x[0] for x in digits]==a['digits'][:2],'digit encoding')
idx=a['digits'][:2]
def inputs(s):
 f=s+'_theory.jsonl';need(fh(f)==th['theory_prediction_sha256'][s],'theory input hash');rs=read(f)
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
 f=s+'_labels.jsonl';need(fh(f)==sel['files_sha256'][f],'label hash');d={r['id']:r for r in read(f)}
 need(set(d)=={r['id'] for r in rs},'label join')
 for r in rs:
  c=d[r['id']]['choices'];r['choices']={pid:(v if isinstance(v,list) else [v]) for pid,v in c.items()}
  y=[y for v in r['choices'].values() for y in v];need(all(y0 in (0,1) for y0 in y),'binary')
  r['n']=len(y);r['q']=float(np.mean(y))
def soft(z,T=1):
 x=np.asarray(z)/T;v=np.exp(x-x.max());return float(v[1]/v.sum())
def ce(p,q):
 p=min(1-1e-12,max(1e-12,p));return -q*math.log(p)-(1-q)*math.log1p(-p)
def avg(rs,f):return float(np.mean([ce(f(r),r['q']) for r in rs]))
v=inputs('dev_validation');labels('dev_validation',v)
key=th['selected_theory']
T=min([.5,1,2,4,8],key=lambda t:avg(v,lambda r:soft(r['adapter_logits'],t)))
def mix(r,alpha):return (1-alpha)*r['theory'][key]+alpha*soft(r['adapter_logits'],T)
alpha=min([0,.25,.5,.75,1],key=lambda x:avg(v,lambda r:mix(r,x)))
config={'theory_expert':key,'temperature':T,'alpha':alpha,'dev_validation_expert_ce':avg(v,lambda r:r['theory'][key]),'dev_validation_mixture_ce':avg(v,lambda r:mix(r,alpha))}
save('validation_config.json',config);print('FROZEN',json.dumps(config),flush=True)
t=inputs('external')
for r in t:r['pred']={'uniform':.5,**r['theory'],'manager_v0':soft(r['base_logits']),'manager_adapter':soft(r['adapter_logits']),'calibrated_manager':soft(r['adapter_logits'],T),'theory_informed':mix(r,alpha)}
labels('external',t)
def metrics(rs,k):
 ps=np.array([r['pred'][k] for r in rs]);qs=np.array([r['q'] for r in rs]);ns=np.array([r['n'] for r in rs]);loss=np.array([ce(p,q) for p,q in zip(ps,qs)])
 brier=2*(qs*(1-ps)**2+(1-qs)*ps**2)
 acc=np.where(ps>.5,qs,1-qs)
 return {'groups':len(rs),'responses':int(ns.sum()),'macro_ce':float(loss.mean()),'micro_nll':float(np.average(loss,weights=ns)),'micro_brier':float(np.average(brier,weights=ns)),'macro_tv':float(np.abs(ps-qs).mean()),'micro_accuracy':float(np.average(acc,weights=ns))}
scores={k:metrics(t,k) for k in t[0]['pred']}
for k,s in scores.items():
 losses=[ce(r['pred'][k],y) for r in t for v in r['choices'].values() for y in v]
 need(abs(sum(losses)/len(losses)-s['micro_nll'])<1e-11,'micro nll')
ids=sorted(set().union(*(set(r['choices']) for r in t)))
need(len(ids)==286 and sum(r['n'] for r in t)==17002,'test counts')
N=np.array([[len(r['choices'].get(pid,[])) for pid in ids] for r in t]);Y=np.array([[sum(r['choices'].get(pid,[])) for pid in ids] for r in t])
rng=np.random.default_rng(1208);B=2000
w=rng.multinomial(len(ids),np.ones(len(ids))/len(ids),size=B)
den=N@w.T;need((den>0).all(),'bootstrap coverage')
q=Y@w.T/den
boot={}
for k in scores:
 pp=np.clip(np.array([r['pred'][k] for r in t]),1e-12,1-1e-12)
 boot[k]=(-q*np.log(pp)[:,None]-(1-q)*np.log1p(-pp)[:,None]).mean(0)
contrasts={}
for k in scores:
 contrasts[k]={'delta_macro_ce_vs_population':scores[k]['macro_ce']-scores['population']['macro_ce'],'conditional_person_cluster95':np.quantile(boot[k]-boot['population'],[.025,.975]).tolist()}
# Aggregate per-stimulus report only, no IDs.
raw=read('external_inputs.jsonl');mp={r['id']:r['lotteries'][-1] for r in raw}
curves=[{'win_probability':mp[r['id']],'n':r['n'],'observed_risky_rate':r['q'],'predictions':r['pred']} for r in t]
out={'selection_sha256':fh('selection_receipt.json'),'theory_receipt_sha256':fh('theory_receipt.json'),'config_sha256':fh('validation_config.json'),'base_revision':old['base_revision'],'base_sha256':old['weights_sha256'],'adapter_sha256':old['adapter_sha256'],'native_forward_rows':len(v)+len(t),'config':config,'scores':scores,'contrasts':contrasts,'curves':curves,'mean_external_digit_mass':float(np.mean([r['digit_mass'] for r in t])),'independent_micro_nll':True,'promotion':False,'limits':'external one study only; 11 probability conditions repeated within 286 participants; conditional participant bootstrap not cross-study inference; cross-source identity and base pretraining unknown; no latest model, RL or official BEAST-GB run'}
save('eval_receipt.json',out);print('RESULT',json.dumps({k:out[k] for k in ['native_forward_rows','config','scores','contrasts','mean_external_digit_mass']}),flush=True)
