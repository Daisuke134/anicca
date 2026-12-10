"""Native frozen Manager + previous rank4 residual + validation-only calibrated mixture."""
import json,hashlib,os,itertools
from pathlib import Path
import torch,numpy as np
from transformers import AutoTokenizer,AutoModelForCausalLM
os.umask(0o077)
o=Path('prior');p=Path('posttrain');base=Path('/tmp/anicca-twin.bn9Gty/manager-v0')
def require(ok,msg):
    if not ok:raise ValueError(msg)
def fh(p):return hashlib.file_digest(open(p,'rb'),'sha256').hexdigest()
def read(p):
    with open(p) as f:return [json.loads(l) for l in f]
def save(p,r):p.write_text(json.dumps(r,indent=2,allow_nan=False)+'\n')
sel=json.load(open(o/'selection_receipt.json'));old=json.load(open(p/'fit_receipt.json'))
require(fh(base/'model.safetensors')==old['weights_sha256'],'base digest')
require(fh(p/'output_adapter.pt')==old['adapter_sha256'],'adapter digest')
torch.set_num_threads(2)
model=AutoModelForCausalLM.from_pretrained(base,local_files_only=True).eval().to('cpu')
tok=AutoTokenizer.from_pretrained(base,local_files_only=True);tok.padding_side='left'
if tok.pad_token is None:tok.pad_token=tok.eos_token
a=torch.load(p/'output_adapter.pt',weights_only=True,map_location='cpu')
require(a['base_sha256']==old['weights_sha256'],'adapter base')
net=torch.nn.Sequential(torch.nn.Linear(576,4,bias=False),torch.nn.Linear(4,9,bias=False));net.load_state_dict(a['state_dict']);net.eval()
digits=[tok.encode(str(k),add_special_tokens=False) for k in range(1,10)]
require(all(len(t)==1 for t in digits) and [t[0] for t in digits]==a['digits'],'digit mapping')
idx=a['digits']
def infer(side):
    f=o/f'{side}_inputs.jsonl';require(fh(f)==sel['files_sha256'][f.name],'input digest')
    rs=read(f);ret=[]
    with torch.no_grad():
        for j in range(0,len(rs),4):
            chunk=rs[j:j+4]
            prompts=[tok.apply_chat_template([{'role':'user','content':r['prompt']}],tokenize=False,add_generation_prompt=True) for r in chunk]
            z=tok(prompts,padding=True,return_tensors='pt',add_special_tokens=False)
            res=model(**z,output_hidden_states=True,use_cache=False)
            b=res.logits[:,-1,:].float();h=res.hidden_states[-1][:,-1,:].float()
            l=b[:,idx]+net(h/a['scale'])
            for i,r in enumerate(chunk):
                n=r['n']
                ret.append(dict(id=r['id'],lane=r['lane'],n=n,pop=r['pop'],personal=r['personal'],base_logits=b[i,idx[:n]].tolist(),adapter_logits=l[i,:n].tolist(),digit_mass=float(torch.softmax(b[i],dim=0)[idx[:n]].sum())))
            print('FORWARDS',side,j+len(chunk),len(rs),flush=True)
    return ret
def targets(side,rs):
    f=o/f'{side}_labels.jsonl';require(fh(f)==sel['files_sha256'][f.name],'label digest')
    d={r['id']:r['target'] for r in read(f)}
    require(len(d)==len(rs),'labels')
    for r in rs:
        r['y']=np.asarray(d[r['id']],float)
        require(r['y'].shape==(r['n'],) and r['y'].sum()==1,'one hot')
def soft(z,T=1):
    z=np.array(z,dtype=float)/T;v=np.exp(z-z.max());return v/v.sum()
def loss(p,y):return float(-np.dot(y,np.log(np.maximum(p,1e-12))))
def mix(r,T,beta,alpha):
    prior=(1-beta)*np.array(r['pop'])+beta*np.array(r['personal'])
    return (1-alpha)*prior+alpha*soft(r['adapter_logits'],T)
val=infer('validation');targets('validation',val)
grid=[0,.25,.5,.75,1];config={}
for lane in ['known','held']:
    rs=[r for r in val if r['lane']==lane]
    T=min([.5,1,2,4,8],key=lambda t:np.mean([loss(soft(r['adapter_logits'],t),r['y']) for r in rs]))
    # tie preference: smallest total complexity, then smaller alpha, beta
    def obj(pair):
        beta,alpha=pair
        return (round(float(np.mean([loss(mix(r,T,beta,alpha),r['y']) for r in rs])),12),alpha+beta,alpha,beta)
    beta,alpha=min(itertools.product(grid,grid),key=obj)
    config[lane]={'T':T,'beta':beta,'alpha':alpha,'validation_nll':obj((beta,alpha))[0],'n':len(rs)}
save(o/'validation_config.json',config)
print('FROZEN',json.dumps(config),flush=True)
# No test input loaded by inference code until validation parameters are persisted.
test=infer('test')
# Compute predictions before reading test labels.
def predictions(r):
    c=config[r['lane']]
    return {'uniform':np.full(r['n'],1/r['n']),'population':np.array(r['pop']),'personal':np.array(r['personal']),'manager_v0':soft(r['base_logits']),'manager_adapter':soft(r['adapter_logits']),'calibrated_adapter':soft(r['adapter_logits'],c['T']),'prior_conditioned':mix(r,c['T'],c['beta'],c['alpha'])}
for r in test:r['pred']=predictions(r)
targets('test',test)
def score(rs,k):
    ps=[r['pred'][k] for r in rs];ys=[r['y'] for r in rs]
    ls=np.array([loss(p,y) for p,y in zip(ps,ys)])
    correct=np.array([p.argmax()==y.argmax() for p,y in zip(ps,ys)],float);conf=np.array([p.max() for p in ps]);bins=np.minimum((conf*5).astype(int),4)
    return {'n':len(rs),'nll':float(ls.mean()),'accuracy':float(correct.mean()),'brier':float(np.mean([((p-y)**2).sum() for p,y in zip(ps,ys)])),'ece5':float(sum((bins==i).sum()*abs(conf[bins==i].mean()-correct[bins==i].mean()) for i in range(5) if (bins==i).any())/len(rs))}
results={};contrasts={}
for lane in ['known','held','all']:
    rs=[r for r in test if lane=='all' or r['lane']==lane]
    results[lane]={k:score(rs,k) for k in rs[0]['pred']}
    contrasts[lane]={}
    for k in ['population','personal','manager_adapter']:
        dif=np.array([loss(r['pred']['prior_conditioned'],r['y'])-loss(r['pred'][k],r['y']) for r in rs])
        # descriptive case resampling, not independent question-level CI
        rng=np.random.default_rng(1092);draw=dif[rng.integers(0,len(dif),size=(2000,len(dif)))].mean(1)
        contrasts[lane][k]={'delta_nll':float(dif.mean()),'case_bootstrap95_descriptive':np.quantile(draw,[.025,.975]).tolist()}
out={'selection_sha256':fh(o/'selection_receipt.json'),'validation_config_sha256':fh(o/'validation_config.json'),'base_revision':old['base_revision'],'base_sha256':old['weights_sha256'],'adapter_sha256':old['adapter_sha256'],'forward_rows':len(val)+len(test),'config':config,'scores':results,'contrasts':contrasts,'mean_test_digit_mass':float(np.mean([r['digit_mass'] for r in test])),'promotion':all(results[l]['prior_conditioned']['nll']<min(results[l]['population']['nll'],results[l]['personal']['nll']) for l in ['known','held']),'limits':'48 native forward rows; 24 test people, held 3 question families; case bootstrap ignores question dependence; prior is train-only exact question, personal is history-pattern cohort shrinkage not individual repeated labels; no external cohort, no semantic or base pretraining certification, no new neural weight training'}
save(o/'eval_receipt.json',out);print('RESULT',json.dumps(out),flush=True)
