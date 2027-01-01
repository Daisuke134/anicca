import pathlib as P,json,random,hashlib,time,math
import mlx.core as mx,mlx.nn as nn,mlx.optimizers as optim
from mlx.utils import tree_flatten
from mlx_lm import load,generate
from mlx_lm.tuner.utils import linear_to_lora_layers
from mlx_lm.sample_utils import make_sampler
p=P.Path.cwd(); f=json.loads((p/'freeze.json').read_text()); cfg=f['config']
sft=P.Path(f['sft']); ac=json.loads((sft/'adapter_config.json').read_text())
def init():
 mx.random.seed(cfg['seed'])
 m,t=load(f['model']);m.freeze();linear_to_lora_layers(m,ac['num_layers'],ac['lora_parameters']);m.load_weights(str(sft/'adapters.safetensors'),strict=False);m.eval()
 assert all('lora_' in k for k,v in tree_flatten(m.trainable_parameters()))
 return m,t
def seq(msg,line,tok):
 pre=tok.apply_chat_template(msg,add_generation_prompt=True);whole=tok.apply_chat_template(msg+[{'role':'assistant','content':line}]);assert whole[:len(pre)]==pre
 return mx.array([whole]),len(pre)
def lp(m,s):
 a,o=s; logits=m(a[:,:-1]);return -nn.losses.cross_entropy(logits[:,o-1:,:].astype(mx.float32),a[:,o:]).sum()
def n(s):return s[0].shape[1]-s[1]
m,tok=init();pairs=[]
for r in f['pairs']:
 a,b=seq(r['messages'],r['chosen'],tok),seq(r['messages'],r['rejected'],tok)
 assert n(a)==r['chosen_tokens'] and n(b)==r['rejected_tokens']
 x,y=lp(m,a),lp(m,b);mx.eval(x,y);pairs.append((a,b,x.item(),y.item()))
del m,tok;mx.clear_cache()
metrics={}
order=list(range(len(pairs)));random.Random(cfg['seed']).shuffle(order)
for arm in ['dpo','anchored','extra_sft']:
 m,tok=init(); opt=optim.Adam(learning_rate=cfg['lr']);start=time.monotonic()
 def loss(m,a,b,ref):
  x=lp(m,a)
  if arm=='extra_sft':return -x/n(a)
  y=lp(m,b);d=cfg['beta']*(x-y-ref)
  v=mx.logaddexp(mx.array(0.,dtype=mx.float32),-d)
  return v+cfg['anchor_weight']*(-x/n(a)) if arm=='anchored' else v
 vg=nn.value_and_grad(m,loss);logs=[]
 for i in order:
  a,b,x,y=pairs[i];v,g=vg(m,a,b,x-y);opt.update(m,g);mx.eval(m.parameters(),opt.state,v)
  assert math.isfinite(v.item()); logs.append(v.item());print(arm,len(logs),v.item(),flush=True)
 out=p/arm;out.mkdir();(out/'adapter_config.json').write_text(json.dumps(ac));mx.save_safetensors(str(out/'adapters.safetensors'),dict(tree_flatten(m.trainable_parameters())))
 post=[]
 for a,b,x,y in pairs:
  u,v=lp(m,a),lp(m,b);mx.eval(u,v);post.append(dict(ref_chosen=x,ref_rejected=y,chosen=u.item(),rejected=v.item(),ct=n(a),rt=n(b)))
 metrics[arm]=dict(steps=len(logs),loss=logs,post=post,seconds=time.monotonic()-start,sha=hashlib.sha256((out/'adapters.safetensors').read_bytes()).hexdigest(),trainable=sum(v.size for k,v in tree_flatten(m.trainable_parameters())))
 (p/'train_metrics.json').write_text(json.dumps(metrics,indent=2))
 del m,tok;mx.clear_cache()
for arm in f['arms']:
 adapter=None if arm=='base' else f['sft'] if arm=='sft' else str(p/arm)
 m,tok=load(f['model'],adapter_path=adapter)
 for split in ['old_dev','new_dev']:
  for name,rule,h1,h2,cue,plan,criterion in f[split]:
   for skill in [False,True]:
    msg=[{'role':'system','content':f['common']+('\n'+f['skill'] if skill else '')+'\n'+rule+'\n舞台裏の行動案：'+plan},{'role':'user','content':h1},{'role':'assistant','content':h2},{'role':'user','content':cue}]
    prompt=tok.apply_chat_template(msg,tokenize=False,add_generation_prompt=True);mx.random.seed(42);t=time.monotonic()
    line=generate(m,tok,prompt=prompt,max_tokens=cfg['max_tokens'],sampler=make_sampler(temp=0.),verbose=False)
    r=dict(arm=arm,split=split,scene=name,skill=skill,line=line,seconds=time.monotonic()-t,criterion=criterion)
    with (p/'outputs.jsonl').open('a',encoding='utf8') as w:w.write(json.dumps(r,ensure_ascii=False)+'\n')
    print(arm,split,name,skill,repr(line),flush=True)
 del m,tok;mx.clear_cache()
print('DONE',flush=True)
