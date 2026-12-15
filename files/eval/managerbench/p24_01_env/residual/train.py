"""Frozen Manager features; train native residual heads without external labels."""
import os,json,hashlib,ast,math
from pathlib import Path
import torch,numpy as np
from transformers import AutoTokenizer,AutoModelForCausalLM
from scipy.special import expit,logit
os.umask(0o077);torch.manual_seed(1209);torch.set_num_threads(2)
def need(x,m):
 if not x:raise ValueError(m)
def fh(p):return hashlib.file_digest(open(p,'rb'),'sha256').hexdigest()
def read(p):return [json.loads(l) for l in open(p)]
def save(p,d):Path(p).write_text(json.dumps(d,indent=2,allow_nan=False)+'\n')
s=json.load(open('selection_receipt.json'));old=Path('/tmp/anicca-theory.Aegcaq');th=json.load(open(old/'theory_receipt.json'))
need(fh(old/'cptcode.py')=='2ab7bc8beef3b94dc5c6bf5173c6b63e8aba3627aebf7e9c3f8f44e882c261d9','CPT')
tree=ast.parse((old/'cptcode.py').read_text());names={'Outcome','Prospect','ValueFunction','WeightingFunction','Individual'};ns={'np':np}
exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.ClassDef) and n.name in names],type_ignores=[]),'CPT','exec'),ns)
O,P,I=(ns[k] for k in ('Outcome','Prospect','Individual'));cpt=I(lampda=2.25,alpha=.88,beta=.88,gamma=.61,delta=.69)
beast=json.load(open('beast.json'));need(beast['source_sha256']=='99ab8605fa1822cbd577a024a3dabffd9f7a59ca6d9da77a5361fc46f3b05485','BEAST')
base=Path('base');p=Path('/tmp/anicca-twin-env.uwBmYH/posttrain');prior=json.load(open(p/'fit_receipt.json'))
need(fh(base/'model.safetensors')==prior['weights_sha256'] and fh(p/'output_adapter.pt')==prior['adapter_sha256'],'model hashes')
model=AutoModelForCausalLM.from_pretrained(base,local_files_only=True).eval().to('cpu');model.requires_grad_(False)
tok=AutoTokenizer.from_pretrained(base,local_files_only=True);tok.padding_side='left'
if tok.pad_token is None:tok.pad_token=tok.eos_token
a=torch.load(p/'output_adapter.pt',weights_only=True,map_location='cpu')
adapter=torch.nn.Sequential(torch.nn.Linear(576,4,bias=False),torch.nn.Linear(4,9,bias=False));adapter.load_state_dict(a['state_dict']);adapter.eval()
idx=[tok.encode(str(i),add_special_tokens=False) for i in (1,2)];need(all(len(v)==1 for v in idx) and [v[0] for v in idx]==a['digits'][:2],'tokens');idx=[v[0] for v in idx]
def load(side):
 f=side+'_inputs.jsonl';need(fh(f)==s['files_sha256'][f],'inputs');rs=read(f);b={v['id']:v['p'] for v in beast['results'][side]};need(set(b)=={r['id'] for r in rs},'beast join')
 X=[];v0=[];ad=[]
 for r in rs:
  h,l,p,H,L,Pb=r['lotteries'];sc=max(abs(h),abs(l),abs(H),abs(L),1e-12);h,l,H,L=[z/sc for z in [h,l,H,L]]
  ev=H*Pb+L*(1-Pb)-h*p-l*(1-p)
  def val(h,l,p):return cpt.V_of_f(P(outcomes=[O(size=h,probability=p),O(size=l,probability=1-p)]))
  cv=val(H,L,Pb)-val(h,l,p)
  r['theory']={'ev':float(expit(th['ev_logit'][0]+th['ev_logit'][1]*ev)),'cpt':float(expit(th['cpt_logit'][0]+th['cpt_logit'][1]*cv)),'beast_lapse':.01+.98*b[r['id']]}
 with torch.no_grad():
  for j in range(0,len(rs),4):
   batch=rs[j:j+4];prompts=[tok.apply_chat_template([{'role':'user','content':r['prompt']}],tokenize=False,add_generation_prompt=True) for r in batch];z=tok(prompts,padding=True,return_tensors='pt',add_special_tokens=False)
   o=model(**z,output_hidden_states=True,use_cache=False);h=o.hidden_states[-1][:,-1,:].float();b=o.logits[:,-1,idx].float();X.append(h);v0.extend(b.softmax(-1)[:,1].tolist());ad.extend((b+adapter(h/a['scale'])[:,:2]).softmax(-1)[:,1].tolist())
   print('FORWARD',side,j+len(batch),flush=True)
 return rs,torch.cat(X),np.array(v0),np.array(ad)
def labels(side,rs):
 f=side+'_labels.jsonl';need(fh(f)==s['files_sha256'][f],'labels');d={r['id']:r['choices'] for r in read(f)};need(set(d)=={r['id'] for r in rs},'join')
 for r in rs:
  r['choices']={k:(v if isinstance(v,list) else [v]) for k,v in d[r['id']].items()};y=[x for v in r['choices'].values() for x in v];need(all(x in (0,1) for x in y),'binary');r['q']=sum(y)/len(y);r['n']=len(y)
def ce(p,q):
 p=np.clip(p,1e-12,1-1e-12);return -q*np.log(p)-(1-q)*np.log1p(-p)
def arr(rs,key):return np.array([r['theory'][key] for r in rs])
def yq(rs):return np.array([r['q'] for r in rs])
tr,X,_,_=load('dev_train');labels('dev_train',tr);va,V,_,_=load('dev_validation');labels('dev_validation',va)
mu=X.mean(0);sd=X.std(0,unbiased=False).clamp_min(.01);X=(X-mu)/sd;V=(V-mu)/sd
y=torch.tensor(yq(tr),dtype=torch.float32);n=torch.tensor([r['n'] for r in tr],dtype=torch.float32);n=n/n.sum();keys=['ev','cpt','beast_lapse'];heads={};biases={};history={}
def offset(rs,k):return torch.tensor(logit(np.clip(arr(rs,k),1e-6,1-1e-6)),dtype=torch.float32)
def fit(k):
 off=offset(tr,k);head=torch.nn.Sequential(torch.nn.Linear(576,4,bias=False),torch.nn.Tanh(),torch.nn.Linear(4,1,bias=False));torch.nn.init.zeros_(head[-1].weight)
 opt=torch.optim.AdamW(head.parameters(),lr=.01);losses=[]
 for i in range(100):
  res=head(X).squeeze(-1);loss=(torch.nn.functional.binary_cross_entropy_with_logits(off+res,y,reduction='none')*n).sum()+.01*res.square().mean();opt.zero_grad();loss.backward();opt.step();losses.append(float(loss.detach()))
 bias=torch.nn.Parameter(torch.zeros(()));op=torch.optim.AdamW([bias],lr=.01)
 for _ in range(100):
  loss=(torch.nn.functional.binary_cross_entropy_with_logits(off+bias,y,reduction='none')*n).sum()+.01*bias.square();op.zero_grad();loss.backward();op.step()
 return head,float(bias.detach()),losses
for k in keys:heads[k],biases[k],history[k]=fit(k)
def residual(rs,Z,k,alpha):
 with torch.no_grad():return torch.sigmoid(offset(rs,k)+alpha*heads[k](Z).squeeze(-1)).numpy()
val={k:float(ce(arr(va,k),yq(va)).mean()) for k in keys};key=min(keys,key=val.get)
alphas=[0,.25,.5,1];grid={str(v):float(ce(residual(va,V,key,v),yq(va)).mean()) for v in alphas};alpha=min(alphas,key=lambda v:grid[str(v)])
config={'theory':key,'alpha':alpha,'val_theory_ce':val,'val_residual_grid':grid,'val_intercept_ce':float(ce(expit(logit(arr(va,key))+biases[key]),yq(va)).mean()),'biases':biases}
save('validation_config.json',config)
torch.save({'heads':{k:h.state_dict() for k,h in heads.items()},'mean':mu,'std':sd,'config':config,'base_sha256':prior['weights_sha256']},'residual_heads.pt')
print('FROZEN',json.dumps(config),flush=True)
te,T,b0,ad=load('external');T=(T-mu)/sd
pop=(sum(r['q']*r['n'] for r in tr)+1)/(sum(r['n'] for r in tr)+2)
pred={'uniform':np.full(len(te),.5),'population':np.full(len(te),pop),**{k:arr(te,k) for k in keys},'manager_v0':b0,'manager_adapter':ad,'theory_selected':arr(te,key),'intercept_residual':expit(logit(arr(te,key))+biases[key]),'neural_residual_full':residual(te,T,key,1),'neural_residual_selected':residual(te,T,key,alpha)}
labels('external',te);q=yq(te);N=np.array([r['n'] for r in te]);scores={}
for k,v in pred.items():
 scores[k]={'macro_ce':float(ce(v,q).mean()),'micro_nll':float(np.average(ce(v,q),weights=N)),'macro_tv':float(np.abs(v-q).mean()),'accuracy':float(np.average(np.where(v>.5,q,1-q),weights=N))}
 need(abs(sum(float(ce(v[i],x)) for i,r in enumerate(te) for vs in r['choices'].values() for x in vs)/N.sum()-scores[k]['micro_nll'])<1e-10,'independent NLL')
ids=sorted(set().union(*(set(r['choices']) for r in te)));A=np.array([[len(r['choices'].get(i,[])) for i in ids] for r in te]);B=np.array([[sum(r['choices'].get(i,[])) for i in ids] for r in te])
rng=np.random.default_rng(1209);w=rng.multinomial(len(ids),np.ones(len(ids))/len(ids),size=2000);den=A@w.T;need((den>0).all(),'bootstrap');qs=B@w.T/den
boot={k:ce(v[:,None],qs).mean(0) for k,v in pred.items()}
contrasts={k:{'delta_vs_theory':scores[k]['macro_ce']-scores['theory_selected']['macro_ce'],'conditional_cluster95':np.quantile(v-boot['theory_selected'],[.025,.975]).tolist()} for k,v in boot.items()}
out={'selection_sha256':fh('selection_receipt.json'),'beast_sha256':fh('beast.json'),'config_sha256':fh('validation_config.json'),'heads_sha256':fh('residual_heads.pt'),'base_sha256':prior['weights_sha256'],'adapter_sha256':prior['adapter_sha256'],'forward_rows':len(tr)+len(va)+len(te),'parameters_per_head':sum(x.numel() for x in heads[key].parameters()),'gradient_steps':300,'intercept_steps':300,'train_loss_start_end':{k:[v[0],v[-1]] for k,v in history.items()},'config':config,'scores':scores,'contrasts':contrasts,'test_groups':len(te),'test_people':len(ids),'test_responses':int(N.sum()),'curves':[{'lotteries':r['lotteries'],'n':r['n'],'observed':r['q'],'predictions':{k:float(v[i]) for k,v in pred.items()}} for i,r in enumerate(te)],'promotion':False,'limits':'frozen v0 only; one external paper, no cross-source person or pretraining proof, no individual history; conditional participant bootstrap; full BEAST-GB not run'}
save('eval_receipt.json',out);print('RESULT',json.dumps({k:out[k] for k in ['forward_rows','parameters_per_head','train_loss_start_end','config','scores','contrasts']}),flush=True)
