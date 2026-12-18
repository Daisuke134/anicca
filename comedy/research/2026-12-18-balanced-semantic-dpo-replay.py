import pathlib as P,json,random,hashlib,time,shutil,math
import mlx.core as mx,mlx.nn as nn,mlx.optimizers as optim
from mlx.utils import tree_flatten
from mlx_lm import load,generate
from mlx_lm.tuner.utils import linear_to_lora_layers
from mlx_lm.sample_utils import make_sampler
p=P.Path.cwd();f=json.loads((p/'freeze.json').read_text()); cfg=f['config']; mx.random.seed(cfg['seed'])
sft=P.Path(f['sft']); ac=json.loads((sft/'adapter_config.json').read_text())
model,tok=load(f['model']);model.freeze();linear_to_lora_layers(model,ac['num_layers'],ac['lora_parameters']);model.load_weights(str(sft/'adapters.safetensors'),strict=False);model.eval()
params=dict(tree_flatten(model.trainable_parameters()));assert params and all('lora_' in k for k in params)
def seq(msg,line):
 pre=tok.apply_chat_template(msg,add_generation_prompt=True); whole=tok.apply_chat_template(msg+[{'role':'assistant','content':line}]); assert whole[:len(pre)]==pre
 return mx.array([whole]),len(pre)
def lp(m,seq):
 a,o=seq; logits=m(a[:,:-1]); ce=nn.losses.cross_entropy(logits[:,o-1:,:].astype(mx.float32),a[:,o:]);return -ce.sum()
def gap(m,a,b):return lp(m,a)-lp(m,b)
pairs=[]
for r in f['pairs']:
 a,b=seq(r['messages'],r['chosen']),seq(r['messages'],r['rejected'])
 assert a[0].shape[1]-a[1]==r['chosen_tokens'] and b[0].shape[1]-b[1]==r['rejected_tokens']
 g=gap(model,a,b);mx.eval(g);pairs.append((a,b,g.item()))
def loss(m,a,b,ref):
 d=cfg['beta']*(gap(m,a,b)-ref)
 return mx.logaddexp(mx.array(0.,dtype=mx.float32),-d)
vg=nn.value_and_grad(model,loss);opt=optim.Adam(learning_rate=cfg['lr']); rng=random.Random(cfg['seed'])
out=p/'adapter';out.mkdir();(out/'adapter_config.json').write_text(json.dumps(ac))
logs=[];start=time.monotonic();step=0
for ep in range(cfg['epochs']):
 order=list(range(len(pairs)));rng.shuffle(order)
 for i in order:
  a,b,ref=pairs[i]; v,g=vg(model,a,b,ref);opt.update(model,g);mx.eval(model.parameters(),opt.state,v)
  step+=1; x=dict(step=step,pair=f['pairs'][i]['id'],loss=v.item(),reference_gap=ref);assert math.isfinite(x['loss']);logs.append(x);print(x,flush=True)
  if step==len(pairs) or step==len(pairs)*cfg['epochs']:
   mx.save_safetensors(str(out/f'{step:07d}_adapters.safetensors'),dict(tree_flatten(model.trainable_parameters())))
mx.save_safetensors(str(out/'adapters.safetensors'),dict(tree_flatten(model.trainable_parameters())))
post=[]
for a,b,ref in pairs:
 g=gap(model,a,b);mx.eval(g);post.append(g.item()-ref)
(p/'train_metrics.json').write_text(json.dumps(dict(steps=step,logs=logs,relative_gap_after=post,reference_gaps=[r[2] for r in pairs],seconds=time.monotonic()-start,trainable=sum(v.size for v in params.values()),peak_memory=mx.get_peak_memory()),indent=2))
del model,tok;mx.clear_cache()
for arm,adapter in [('base',None),('sft',f['sft']),('dpo',str(out))]:
 model,tok=load(f['model'],adapter_path=adapter)
 for split in ['old_dev','new_dev']:
  for name,rule,h1,h2,cue,plan,criterion in f[split]:
   for skill in [False,True]:
    msg=[{'role':'system','content':f['common']+('\n'+f['skill'] if skill else '')+'\n'+rule+'\n舞台裏の行動案：'+plan},{'role':'user','content':h1},{'role':'assistant','content':h2},{'role':'user','content':cue}]
    prompt=tok.apply_chat_template(msg,tokenize=False,add_generation_prompt=True);mx.random.seed(42);t=time.monotonic()
    line=generate(model,tok,prompt=prompt,max_tokens=cfg['max_tokens'],sampler=make_sampler(temp=0.),verbose=False)
    r=dict(arm=arm,split=split,scene=name,skill=skill,line=line,seconds=time.monotonic()-t,criterion=criterion)
    with (p/'outputs.jsonl').open('a',encoding='utf8') as w:w.write(json.dumps(r,ensure_ascii=False)+'\n')
    print(arm,split,name,skill,repr(line),flush=True)
 del model,tok;mx.clear_cache()

