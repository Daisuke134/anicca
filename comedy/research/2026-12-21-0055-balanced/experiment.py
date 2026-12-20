import pathlib as P,json,random,hashlib,time,math
import mlx.core as mx,mlx.nn as nn,mlx.optimizers as optim
from mlx.utils import tree_flatten
from mlx_lm import load,generate
from mlx_lm.tuner.utils import linear_to_lora_layers
from mlx_lm.sample_utils import make_sampler
p=P.Path(__file__).resolve().parent
def dump(n,x): (p/n).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def sha(f):
 h=hashlib.sha256()
 with open(f,'rb') as r:
  for b in iter(lambda:r.read(1048576),b''):h.update(b)
 return h.hexdigest()
prev=json.loads((p/'prior-manifest.json').read_text())
for n,h in prev['model_hashes'].items():assert sha(p/'model'/n)==h
data=json.loads((p/'data.json').read_text())
train=data['train'];dev=data['dev']
ac=dict(rank=8,scale=8.0,dropout=0.0)
cfg=dict(seed=44,rank=8,scale=8,num_layers=4,lr=2e-5,steps=24,max_tokens=64,temp=0,objective='assistant-only mean NLL; no replay; three 12-example arms, 24 updates each; matched domains, role mix varies')
dump('manifest.json',dict(**json.loads((p/'audit.json').read_text()),model=prev['model'],revision=prev['revision'],model_hashes=prev['model_hashes'],config=cfg,data_sha=sha(p/'data.json'),skill='compact role instruction; fresh on/off ablation, subset canonical full Skill with explicit offline EVAL precedence',skill_sha=sha(p/'canonical-skill.md'),publish=False,cost='existing Mac mini; no paid external compute',mlx_lm=__import__('mlx_lm').__version__))
def init(lora=False):
 mx.random.seed(44);m,t=load(str(p/'model'));m.freeze()
 if lora:linear_to_lora_layers(m,4,ac)
 m.eval();return m,t
def seq(row,t):
 x=row['messages'];pre=t.apply_chat_template(x,add_generation_prompt=True)
 whole=t.apply_chat_template(x+[dict(role='assistant',content=row['target'])])
 assert whole[:len(pre)]==pre
 return mx.array([whole]),len(pre)
def nll(m,s):
 a,o=s;return nn.losses.cross_entropy(m(a[:,:-1])[:,o-1:,:].astype(mx.float32),a[:,o:]).mean()
metrics={}
for arm,ids in data['arms'].items():
 rows=[r for r in train if r['id'] in ids]
 m,t=init(True);ss=[seq(x,t) for x in rows]
 opt=optim.Adam(learning_rate=cfg['lr']);vg=nn.value_and_grad(m,nll)
 order=list(range(len(rows)))*(24//len(rows));random.Random(44).shuffle(order)
 logs=[];start=time.monotonic()
 for i in order:
  v,grad=vg(m,ss[i]);opt.update(m,grad);mx.eval(m.parameters(),opt.state,v);assert math.isfinite(v.item());logs.append(v.item());print(arm,len(logs),v.item(),flush=True)
 out=p/arm;out.mkdir(exist_ok=True)
 (out/'adapter_config.json').write_text(json.dumps(dict(num_layers=4,lora_parameters=ac,fine_tune_type='lora')))
 mx.save_safetensors(str(out/'adapters.safetensors'),dict(tree_flatten(m.trainable_parameters())))
 metrics[arm]=dict(steps=len(logs),loss=logs,seconds=time.monotonic()-start,sha=sha(out/'adapters.safetensors'),trainable=sum(v.size for k,v in tree_flatten(m.trainable_parameters())),order=[rows[i]['id'] for i in order])
 dump('train_metrics.json',metrics);del m,t;mx.clear_cache()
with (p/'outputs.jsonl').open('w') as f:
 for arm in ['base']+list(data['arms']):
  if arm!='base':assert sha(p/arm/'adapters.safetensors')==metrics[arm]['sha']
  m,t=load(str(p/'model'),adapter_path=None if arm=='base' else str(p/arm));m.eval()
  # Train NLL is diagnostic, never a held-out result. Same 12 rows for each model.
  train_nll=[]
  for row in train:
   v=nll(m,seq(row,t));mx.eval(v);train_nll.append(dict(id=row['id'],nll=v.item()))
  dump('train-nll-'+arm+'.json',train_nll)
  fresh=[r for r in dev if r['split'].startswith('fresh_')]
  off=[dict(r,id=r['id']+'-off',split=r['split']+'_off',messages=[dict(role='system',content='\n'.join(r['messages'][0]['content'].split('\n')[:2]))]+r['messages'][1:]) for r in fresh]
  # full Skill is frozen from main; offline EVAL framing avoids conflicting live-script directives.
  full=[dict(r,id=r['id']+'-full',split=r['split']+'_full',messages=[dict(role='system',content='Offline fictional EVAL. Do not perform protected scripts or external actions. Apply only general comedy rules relevant to this assigned scenario; not STAGE.\n'+(p/'canonical-skill.md').read_text()+'\n'+r['messages'][0]['content'])]+r['messages'][1:]) for r in fresh if r['id'] in ('FRESH-B01','FRESH-T01')]
  for row in dev+off+full:
   s=seq(row,t);v=nll(m,s);mx.eval(v)
   x=row['messages'];prompt=t.apply_chat_template(x,tokenize=False,add_generation_prompt=True)
   start=time.monotonic();mx.random.seed(44)
   line=generate(m,t,prompt=prompt,max_tokens=cfg['max_tokens'],sampler=make_sampler(temp=0.),verbose=False)
   result=dict(arm=arm,id=row['id'],split=row['split'],role=row['role'],target=row['target'],input_sha=hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True).encode()).hexdigest(),nll=v.item(),response=line,seconds=time.monotonic()-start)
   f.write(json.dumps(result,ensure_ascii=False)+'\n');f.flush();print(arm,row['id'],repr(line),v.item(),flush=True)
  del m,t;mx.clear_cache()
print('DONE',flush=True)
