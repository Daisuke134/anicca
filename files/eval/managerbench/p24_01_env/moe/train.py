"""Study-balanced fixed-expert gate, no external labels until freeze."""
import os,json,hashlib,ast,math,collections
from pathlib import Path
import torch,numpy as np
from transformers import AutoTokenizer,AutoModelForCausalLM
from scipy.special import expit,logit
os.umask(0o077);torch.manual_seed(1210);torch.set_num_threads(2)
def need(x,m):
 if not x:raise ValueError(m)
def fh(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):
 with open(p) as f:return [json.loads(l) for l in f]
def save(p,d):Path(p).write_text(json.dumps(d,indent=2,allow_nan=False)+'\n')
sel=json.load(open('selection_receipt.json'));old=Path('/tmp/anicca-theory.Aegcaq');prev=Path('/tmp/anicca-residual.cMb3pQ')
th=json.load(open(old/'theory_receipt.json'));er=json.load(open(prev/'eval_receipt.json'))
need(fh(old/'cptcode.py')=='2ab7bc8beef3b94dc5c6bf5173c6b63e8aba3627aebf7e9c3f8f44e882c261d9','CPT source')
need(fh(prev/'residual_heads.pt')==er['heads_sha256']=='f9b3f36f2ab7cb798eb28a25953a833ab5f8967c9b101e2d5479963417be610d','heads hash')
need(fh(prev/'base/model.safetensors')==er['base_sha256'],'base hash')
ns={'np':np};tree=ast.parse((old/'cptcode.py').read_text());classes={'Outcome','Prospect','ValueFunction','WeightingFunction','Individual'}
exec(compile(ast.Module(body=[x for x in tree.body if isinstance(x,ast.ClassDef) and x.name in classes],type_ignores=[]),'upstream_CPT','exec'),ns)
O,P,I=(ns[k] for k in ['Outcome','Prospect','Individual']);cpt=I(lampda=2.25,alpha=.88,beta=.88,gamma=.61,delta=.69)
beast=json.load(open('beast.json'));need(beast['source_sha256']=='99ab8605fa1822cbd577a024a3dabffd9f7a59ca6d9da77a5361fc46f3b05485','BEAST source')
model=AutoModelForCausalLM.from_pretrained(prev/'base',local_files_only=True).eval().to('cpu');model.requires_grad_(False)
tok=AutoTokenizer.from_pretrained(prev/'base',local_files_only=True);tok.padding_side='left'
if tok.pad_token is None:tok.pad_token=tok.eos_token
a=torch.load(prev/'residual_heads.pt',weights_only=True,map_location='cpu')
need(a['base_sha256']==er['base_sha256'],'head base')
heads={}
for k in ['ev','cpt','beast_lapse']:
 h=torch.nn.Sequential(torch.nn.Linear(576,4,bias=False),torch.nn.Tanh(),torch.nn.Linear(4,1,bias=False));h.load_state_dict(a['heads'][k]);h.eval();heads[k]=h
keys=['population','ev','cpt','beast_lapse','ev_residual','cpt_residual','beast_residual']
def labels(s,rs):
 f=s+'_labels.jsonl';need(fh(f)==sel['files_sha256'][f],'label hash')
 d={r['id']:r for r in read(f)};need(set(d)=={r['id'] for r in rs},'label join')
 return np.array([d[r['id']]['q'] for r in rs]),d
def study_weights(rs):
 c=collections.Counter(r['study'] for r in rs)
 return np.array([1/(len(c)*c[r['study']]) for r in rs])
def read_inputs(s):
 f=s+'_inputs.jsonl';need(fh(f)==sel['files_sha256'][f],'input hash');rs=read(f)
 return rs
tr=read_inputs('train');ty,_=labels('train',tr);tw=study_weights(tr);pop=float(tw@ty)
def compute(s,rs):
 b={r['id']:r['p'] for r in beast['results'][s]};need(set(b)=={r['id'] for r in rs},'beast join')
 feats=[];experts=[];hidden=[]
 for r in rs:
  h,l,p,H,L,Pb=r['lotteries'];sc=max(abs(h),abs(l),abs(H),abs(L),1e-12);h,l,H,L=[v/sc for v in [h,l,H,L]]
  ev=H*Pb+L*(1-Pb)-h*p-l*(1-p)
  sd=abs(H-L)*math.sqrt(Pb*(1-Pb))-abs(h-l)*math.sqrt(p*(1-p))
  def val(h,l,p):return cpt.V_of_f(P(outcomes=[O(size=h,probability=p),O(size=l,probability=1-p)]))
  cv=val(H,L,Pb)-val(h,l,p)
  ps=[pop,float(expit(th['ev_logit'][0]+th['ev_logit'][1]*ev)),float(expit(th['cpt_logit'][0]+th['cpt_logit'][1]*cv)),.01+.98*b[r['id']]]
  experts.append(ps);feats.append([h,l,p,H,L,Pb,ev,sd])
 with torch.no_grad():
  for j in range(0,len(rs),4):
   batch=rs[j:j+4];prompts=[tok.apply_chat_template([{'role':'user','content':r['prompt']}],tokenize=False,add_generation_prompt=True) for r in batch];z=tok(prompts,padding=True,return_tensors='pt',add_special_tokens=False)
   o=model(**z,output_hidden_states=True,use_cache=False);hidden.append(o.hidden_states[-1][:,-1,:].float())
   print('FORWARD',s,j+len(batch),flush=True)
  X=(torch.cat(hidden)-a['mean'])/a['std']
  E=np.array(experts)
  for i,k in enumerate(['ev','cpt','beast_lapse']):
   residual=heads[k](X).squeeze(-1).numpy()
   E=np.column_stack([E,expit(logit(np.clip(E[:,i+1],1e-6,1-1e-6))+residual)])
 F=np.column_stack([np.array(feats),E.std(1)])
 need(np.all(np.isfinite(F)) and np.all((E>0)&(E<1)),'finite')
 return F,E
va=read_inputs('validation');vy,_=labels('validation',va);vw=study_weights(va)
F,E=compute('train',tr);V,Q=compute('validation',va)
mu=F.mean(0);sd=np.maximum(F.std(0),.01);F=(F-mu)/sd;V=(V-mu)/sd
def ce(p,q):
 p=np.clip(p,1e-12,1-1e-12);return -q*np.log(p)-(1-q)*np.log1p(-p)
def fit(context):
 # float64 makes independent arithmetic precise.
 X=torch.tensor(F if context else np.zeros((len(F),0)),dtype=torch.float64);Z=torch.tensor(E,dtype=torch.float64);y=torch.tensor(ty,dtype=torch.float64);w=torch.tensor(tw,dtype=torch.float64)
 B=torch.nn.Parameter(torch.zeros((X.shape[1],len(keys)),dtype=torch.float64));b=torch.nn.Parameter(torch.zeros(len(keys),dtype=torch.float64))
 opt=torch.optim.AdamW([B,b],lr=.03);hist=[]
 for _ in range(200):
  g=(X@B+b).softmax(-1);p=(g*Z).sum(-1);loss=(w*torch.nn.functional.binary_cross_entropy(p,y,reduction='none')).sum()+.01*B.square().mean() if context else (w*torch.nn.functional.binary_cross_entropy(p,y,reduction='none')).sum()
  opt.zero_grad();loss.backward();opt.step();hist.append(float(loss.detach()))
 return B.detach().numpy(),b.detach().numpy(),[hist[0],hist[-1]]
static=fit(False);context=fit(True)
def mix(E,F,state):
 B,b,_=state;z=F@B+b;z-=z.max(1,keepdims=True);g=np.exp(z);g/=g.sum(1,keepdims=True);return (E*g).sum(1),g
def preds(E,F):
 d={k:E[:,i] for i,k in enumerate(keys)};d['uniform']=np.full(len(E),.5);d['equal_mix']=E.mean(1);d['static_stack']=mix(E,np.zeros((len(E),0)),static)[0];d['context_router']=mix(E,F,context)[0];return d
vp=preds(Q,V);scores={k:float(vw@ce(p,vy)) for k,p in vp.items()};selected=min(scores,key=scores.get);best_theory=min(['population','ev','cpt','beast_lapse'],key=scores.get)
cfg={'expert_keys':keys,'selected':selected,'best_theory_validation':best_theory,'validation_study_balanced_ce':scores,'train_population':pop,'train_loss':{'static':static[2],'context':context[2]},'steps_per_router':200,'parameter_count':{'static':len(keys),'context':len(keys)*(F.shape[1]+1)}}
save('validation_config.json',cfg)
save('router_weights.json',{'mean':mu.tolist(),'std':sd.tolist(),'static_bias':static[1].tolist(),'context_W':context[0].tolist(),'context_bias':context[1].tolist(),'config':cfg,'previous_heads_sha256':er['heads_sha256'],'base_sha256':er['base_sha256']})
print('FROZEN',json.dumps(cfg),flush=True)
te=read_inputs('external');U,R=compute('external',te);U=(U-mu)/sd;pd=preds(R,U);pd['selected_router']=pd[selected]
# Only now load external labels.
f='external_labels.jsonl';need(fh(f)==sel['files_sha256'][f],'external labels')
lab={r['id']:r['choices'] for r in read(f)};need(set(lab)=={r['id'] for r in te},'join')
ids=sorted(lab[te[0]['id']]);need(len(ids)==966 and all(set(lab[r['id']])==set(ids) for r in te),'rows')
Y=np.array([[lab[r['id']][i] for i in ids] for r in te]);need(np.all((Y==0)|(Y==1)),'binary')
q=Y.mean(1);scores_test={}
for k,p in pd.items():
 scores_test[k]={'macro_ce':float(ce(p,q).mean()),'micro_nll':float(ce(p[:,None],Y).mean()),'macro_tv':float(np.abs(p-q).mean()),'accuracy':float(np.mean(np.where(p>.5,q,1-q)))}
rng=np.random.default_rng(1210);W=rng.multinomial(len(ids),np.ones(len(ids))/len(ids),size=2000);qboot=Y@W.T/len(ids)
boot={k:ce(p[:,None],qboot).mean(0) for k,p in pd.items()}
theory=min(['population','ev','cpt','beast_lapse'],key=lambda k:scores_test[k]['macro_ce'])
contrasts={k:{'delta_vs_best_external_theory':scores_test[k]['macro_ce']-scores_test[theory]['macro_ce'],'conditional_row_cluster95':np.quantile(v-boot[theory],[.025,.975]).tolist()} for k,v in boot.items()}
g=mix(R,U,context)[1]
out={'selection_sha256':fh('selection_receipt.json'),'beast_sha256':fh('beast.json'),'validation_config_sha256':fh('validation_config.json'),'router_weights_sha256':fh('router_weights.json'),'base_sha256':er['base_sha256'],'prior_heads_sha256':er['heads_sha256'],'native_forward_rows':len(tr)+len(va)+len(te),'config':cfg,'test_scores':scores_test,'best_external_theory':theory,'contrasts':contrasts,'context_mean_weights':dict(zip(keys,g.mean(0).tolist())),'curves':[{'p':r['lotteries'][2],'observed':float(q[i]),'predictions':{k:float(v[i]) for k,v in pd.items()},'context_weights':dict(zip(keys,g[i].tolist()))} for i,r in enumerate(te)],'promotion':False,'limits':'one new paper six conditions, row bootstrap not school/study generalization; CPC18 aggregates no raw counts; earlier expert fits not cross-fitted; old base provenance unknown; no full BEAST-GB or BEAST-Net'}
save('eval_receipt.json',out);print('RESULT',json.dumps({k:out[k] for k in ['native_forward_rows','config','test_scores','best_external_theory','contrasts','context_mean_weights']}),flush=True)
