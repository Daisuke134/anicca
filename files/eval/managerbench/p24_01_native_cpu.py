"""Scoped Manager v0 and local Qwen: identical price-blind prompt, no external calls."""
import json,hashlib,urllib.request,re,sys,time
from pathlib import Path
import numpy as np,pandas as pd
from sklearn.metrics import roc_auc_score
from importlib.metadata import version
d=pd.read_csv('responses_wave1_3_formatted.csv',skiprows=[1]).set_index('TWIN_ID').sort_index()
h=pd.read_csv('history.csv').set_index('pid').sort_index()
assert h.index.equals(d.index)
cat={x['QuestionID']:x for x in json.load(open('catalog.json'))}
ix=np.random.default_rng(1092).permutation(len(d));tr,te=ix[:1646],ix[1646:];sel=te[:4]
targets=[1,3] # fixed item IDs, not selected by outcomes
features=['QID224','QID226','QID227','QID228','QID229','QID230','QID149','QID150','QID151','QID152','QID117','QID119','QID120','QID121','QID122','QID231']
def history(i):
    parts=[]
    for k in features[:4]:
        q=cat[k];v=h.iloc[i][k];opts=q.get('Options',[])
        if pd.notna(v) and float(v).is_integer() and 1<=int(v)<=len(opts):
            parts.append(q['QuestionText']+' Answer: '+opts[int(v)-1])
    return '\n'.join(parts)
rows=[]
for j,i in enumerate(sel):
 for t in targets:
    q=cat[f'QID9_{t}']['QuestionText'].split('The product is priced at:')[0].strip()
    y=int(int(d.iloc[i][f'{t}_Q295'])==1)
    for mode,his in [('own',history(i)),('donor',history(sel[(j+1)%len(sel)])),('none','No personal history available.')]:
        prompt='Predict the actual survey response of this person, not your own preference. Price was randomized but is unavailable to you. Past hypothetical economic choices:\n'+his+'\nTarget: '+q+'\nWould the person buy this product? Answer only 1 for yes or 0 for no.'
        rows.append((j,t,mode,y,prompt))
def summarize(p,y):
    p=np.asarray(p);y=np.asarray(y); z=np.clip(p,1e-12,1-1e-12); b=np.minimum((p*10).astype(int),9)
    return dict(n=len(y),accuracy=float(((p>=.5)==y).mean()),nll=float(np.mean(-y*np.log(z)-(1-y)*np.log1p(-z))),brier=float(np.mean((p-y)**2)),ece10=float(sum((b==k).sum()*abs(p[b==k].mean()-y[b==k].mean()) for k in range(10) if (b==k).any())/len(y)))
def hard(p,y):
    return dict(n=len(y),valid=sum(v is not None for v in p),accuracy=sum(v==t for v,t in zip(p,y))/len(y))
result={'participants':4,'targets':targets,'n_per_mode':8,'model_revision':'757102ac1e0f9d2eff7f42bb45c249e4aedee744','price_blind':True,'models':{},'status':{}}
# Manager v0 native constrained next-token probability, no text sent off-device.
try:
 import torch
 from transformers import AutoModelForCausalLM,AutoTokenizer
 tok=AutoTokenizer.from_pretrained('manager-v0',local_files_only=True);tok.padding_side='left'
 if tok.pad_token is None: tok.pad_token=tok.eos_token
 model=AutoModelForCausalLM.from_pretrained('manager-v0',local_files_only=True).eval()
 device='cpu'; torch.set_num_threads(2)
 model=model.to(device); a=tok.encode('0',add_special_tokens=False);b=tok.encode('1',add_special_tokens=False)
 if len(a)!=1 or len(b)!=1: raise ValueError('not single token')
 pred=[]; masses=[]
 with torch.no_grad():
  for j in range(0,len(rows),4):
   prompts=[tok.apply_chat_template([{'role':'user','content':r[4]}],tokenize=False,add_generation_prompt=True) for r in rows[j:j+4]]
   z=tok(prompts,padding=True,return_tensors='pt',add_special_tokens=False).to(device)
   l=model(**z).logits[:,-1,:].float().cpu()
   pred.extend(torch.softmax(l[:,[a[0],b[0]]],dim=-1)[:,1].tolist())
   masses.extend(torch.softmax(l,dim=-1)[:,[a[0],b[0]]].sum(1).tolist())
 result['models']['manager_v0']={m:summarize([p for p,r in zip(pred,rows) if r[2]==m],[r[3] for r in rows if r[2]==m]) for m in ['own','donor','none']}
 result['models']['manager_v0']['mean_digit_mass']=float(np.mean(masses))
 result['status']['manager_v0']={'device':device,'torch':version('torch'),'transformers':version('transformers'),'forward_rows':len(rows),'weights_sha256':hashlib.sha256(Path('manager-v0/model.safetensors').read_bytes()).hexdigest()}
except Exception as e:
 result['status']['manager_v0']={'error':type(e).__name__+': '+str(e)[:300]}
print('MANAGER',json.dumps(result),flush=True)
Path('native_receipt.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
# same exact content, own model chat format, constrained request not probability comparable.
try:
 p=[]
 for r in rows:
  req=urllib.request.Request('http://127.0.0.1:11434/api/generate',data=json.dumps({'model':'qwen2.5:0.5b','prompt':r[4],'stream':False,'options':{'temperature':0,'num_predict':3,'num_ctx':4096}}).encode(),headers={'Content-Type':'application/json'})
  z=json.load(urllib.request.urlopen(req,timeout=25))['response'].strip()
  p.append(int(z) if z in ('0','1') else None)
 result['models']['qwen_0.5b']={m:hard([v for v,r in zip(p,rows) if r[2]==m],[r[3] for r in rows if r[2]==m]) for m in ['own','donor','none']}
 result['status']['qwen_0.5b']={'requests':len(rows),'model_id':'a8b0c5157701','probabilities':'not exposed; accuracy only'}
except Exception as e: result['status']['qwen_0.5b']={'error':type(e).__name__+': '+str(e)[:200]}
# same 32 cases, common training prior and author hard outputs, not same author input.
base=(np.array([[int(int(d.iloc[i][f'{t}_Q295'])==1) for t in targets] for i in tr]).sum(0)+1)/(len(tr)+2)
truth=[r[3] for r in rows if r[2]=='own']; result['models']['population_prior']=summarize(np.tile(base,len(sel)),truth)
for name,f in [('author_gpt','text.csv'),('author_gemini','gemini.csv'),('human_retest','responses_wave4_formatted.csv')]:
 v=pd.read_csv(f,skiprows=[1]).set_index('TWIN_ID').sort_index(); result['models'][name]=hard([int(int(v.iloc[i][f'{t}_Q295'])==1) for i in sel for t in targets],truth)
Path('native_receipt.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
print('FINAL',json.dumps(result),flush=True)
