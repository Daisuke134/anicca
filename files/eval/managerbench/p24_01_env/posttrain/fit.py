"""Native Manager v0 frozen backbone, rank-4 constrained digit-logit adapter."""
import json,hashlib,os,collections,sys
from pathlib import Path
import torch,numpy as np
from transformers import AutoTokenizer,AutoModelForCausalLM
os.umask(0o077)
out=Path('posttrain'); prev=Path('/tmp/anicca-twin.bn9Gty/manager-v0')
def require(ok,msg):
    if not ok:raise ValueError(msg)
def sha(p):return hashlib.file_digest(open(p,'rb'),'sha256').hexdigest()
def read(p):
    with open(p) as f:
        for l in f:yield json.loads(l)
br=json.load(open(out/'build_receipt.json'))
require(sha(out/'pilot.jsonl')==br['files_sha256']['pilot.jsonl'],'pilot digest')
require(br['no_holdout_contributor_in_train'],'gate')
rows=list(read(out/'pilot.jsonl'))
require(len(rows)==144,'pilot size')
torch.manual_seed(1092);torch.set_num_threads(2)
tok=AutoTokenizer.from_pretrained(prev,local_files_only=True);tok.padding_side='left'
if tok.pad_token is None:tok.pad_token=tok.eos_token
model=AutoModelForCausalLM.from_pretrained(prev,local_files_only=True).eval().to('cpu')
for p in model.parameters():p.requires_grad_(False)
digits=[tok.encode(str(k),add_special_tokens=False) for k in range(1,10)]
require(all(len(x)==1 for x in digits),'digit encoding')
idx=[a[0] for a in digits]
def features(rs):
    xs=[];ls=[];mass=[]
    with torch.no_grad():
        for j in range(0,len(rs),4):
            chunk=rs[j:j+4]
            prompts=[tok.apply_chat_template([{'role':'user','content':r['prompt']}],tokenize=False,add_generation_prompt=True) for r in chunk]
            z=tok(prompts,padding=True,return_tensors='pt',add_special_tokens=False)
            o=model(**z,output_hidden_states=True,use_cache=False)
            h=o.hidden_states[-1][:,-1,:].float();l=o.logits[:,-1,:].float()
            xs.append(h);ls.append(l[:,idx])
            for i,r in enumerate(chunk):mass.append(float(torch.softmax(l[i],dim=0)[idx[:r['n']]].sum()))
            if (j+len(chunk))%16==0:print('FORWARDS',rs[0]['split'],j+len(chunk),len(rs),flush=True)
    return torch.cat(xs),torch.cat(ls),mass
def tensors(rs):
    x,b,m=features(rs)
    y=torch.tensor([r['target']+[0.]*(9-r['n']) for r in rs],dtype=torch.float32)
    mask=torch.arange(9)[None,:]<torch.tensor([r['n'] for r in rs])[:,None]
    return x,b,y,mask,m
train=[r for r in rows if r['split']=='train']; val=[r for r in rows if r['split']=='validation'];test=[r for r in rows if r['split']=='test']
require(len(train)==64 and len(val)==32 and len(test)==48,'partition sizes')
xt,bt,yt,mt,_=tensors(train);xv,bv,yv,mv,_=tensors(val)
# Normalize hidden state using TRAIN statistics only. Single shared low-rank adapter.
scale=xt.square().mean().sqrt().clamp_min(1e-6)
net=torch.nn.Sequential(torch.nn.Linear(xt.shape[1],4,bias=False),torch.nn.Linear(4,9,bias=False))
torch.nn.init.zeros_(net[1].weight)
opt=torch.optim.AdamW(net.parameters(),lr=.01)
def logs(x,b,m):
    return torch.log_softmax((b+net(x/scale)).masked_fill(~m,-1e9),dim=-1)
def loss(x,b,y,m):return -(y*logs(x,b,m)).sum(-1).mean()
best=float('inf');state=None;step_best=0
with torch.no_grad():initial=float(loss(xv,bv,yv,mv))
# include base step0 as valid selection to avoid forced degradation
best=initial;state={k:v.clone() for k,v in net.state_dict().items()}
for step in range(1,41):
    opt.zero_grad();l=loss(xt,bt,yt,mt);l.backward();opt.step()
    with torch.no_grad():
        v=float(loss(xv,bv,yv,mv))
        if v<best:best=v;step_best=step;state={k:w.clone() for k,w in net.state_dict().items()}
net.load_state_dict(state)
torch.save({'state_dict':state,'scale':scale,'base_sha256':sha(prev/'model.safetensors'),'digits':idx},out/'output_adapter.pt')
print('FIT_COMPLETE',step_best,best,flush=True)
# test feature computation strictly after validation selection
xe,be,ye,me,mass=tensors(test)
with torch.no_grad():
    base=torch.softmax(be.masked_fill(~me,-1e9),dim=-1).numpy()
    adapter=logs(xe,be,me).exp().numpy()
# train-only per-question empirical prior from built train groups
prior={r['key']:r['target'] for r in read(out/'distribution_train.jsonl')}
uniform=np.array([[1/r['n']]*r['n']+[0.]*(9-r['n']) for r in test])
pprior=np.array([(prior.get(r['key'],[1/r['n']]*r['n']))+[0.]*(9-r['n']) for r in test])
def score(p,rs):
    q=np.array([r['target']+[0.]*(9-r['n']) for r in rs])
    nll=-(q*np.log(np.maximum(p,1e-12))).sum(-1)
    brier=((p-q)**2).sum(-1)
    result={'n':len(rs),'cross_entropy':float(nll.mean()),'squared_distribution_error':float(brier.mean())}
    if rs[0]['task']=='individual':result['accuracy']=float((p.argmax(-1)==q.argmax(-1)).mean())
    else:
        result['total_variation']=float((np.abs(p-q).sum(-1)/2).mean())
        result['kl']=float((nll+(q*np.log(np.maximum(q,1e-12))).sum(-1)).mean())
    return result
scores={}
for task in ('individual','distribution'):
    for family in ('wave4','mega','all'):
        ids=[i for i,r in enumerate(test) if r['task']==task and (family=='all' or r['family']==family)]
        scores[task+':'+family]={k:score(p[ids],[test[i] for i in ids]) for k,p in [('base',base),('adapter',adapter),('uniform',uniform),('train_question_prior',pprior)]}
rec=dict(base='Manager v0',base_revision='757102ac1e0f9d2eff7f42bb45c249e4aedee744',weights_sha256=sha(prev/'model.safetensors'),adapter_sha256=sha(out/'output_adapter.pt'),adapter_parameters=sum(p.numel() for p in net.parameters()),train_n=len(train),val_n=len(val),test_n=len(test),forward_rows=len(rows),optimizer_steps=40,best_step=step_best,initial_validation_loss=initial,best_validation_loss=best,train_prior_covered=sum(r['key'] in prior for r in test),mean_test_digit_mass=float(np.mean(mass)),scores=scores,limits='fixed tiny pilot, rank4 output residual only, not full SFT/LoRA backbone; same known questions permitted; unknown base pretraining; no independent prospective cohort or promotion')
(out/'fit_receipt.json').write_text(json.dumps(rec,indent=2)+'\n')
print('RECEIPT',json.dumps(rec),flush=True)
