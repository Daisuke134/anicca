# Requires local freeze.json and corrections.json, prior checkpoint; run in a new empty experiment directory.
import pathlib as P,json,time
import mlx.core as mx
from mlx_lm import load,generate
from mlx_lm.sample_utils import make_sampler
p=P.Path.cwd();f=json.loads((p/'freeze.json').read_text())
def msg(row,skill):
 name,rule,h1,h2,cue,plan,criterion=row
 return [{'role':'system','content':f['common']+('\n'+f['skill'] if skill else '')+'\n'+rule+'\n舞台裏の行動案：'+plan},{'role':'user','content':h1},{'role':'assistant','content':h2},{'role':'user','content':cue}]
def run(arm,adapter,splits):
 m,tok=load(f['model'],adapter_path=adapter)
 for split in splits:
  for row in f[split]:
   for skill in ([True] if split=='train' else [False,True]):
    messages=msg(row,skill);prompt=tok.apply_chat_template(messages,tokenize=False,add_generation_prompt=True);mx.random.seed(42);t=time.monotonic()
    line=generate(m,tok,prompt=prompt,max_tokens=100,sampler=make_sampler(temp=0.),verbose=False)
    r=dict(arm=arm,split=split,scene=row[0],skill=skill,line=line,seconds=time.monotonic()-t,criterion=row[-1],messages=messages)
    with (p/'outputs.jsonl').open('a',encoding='utf8') as w:w.write(json.dumps(r,ensure_ascii=False)+'\n')
    print(arm,split,row[0],skill,repr(line),flush=True)
 del m,tok;mx.clear_cache()
if __name__=='__main__' and False:
 run('sft',f['sft'],['train','old_dev','new_dev'])
 run('base',None,['old_dev','new_dev'])

import pathlib as P,json,random,hashlib,time,math
import mlx.core as mx,mlx.nn as nn,mlx.optimizers as optim
from mlx.utils import tree_flatten
from mlx_lm import load
from mlx_lm.tuner.utils import linear_to_lora_layers

p=P.Path.cwd();f=json.loads((p/'freeze.json').read_text());cfg=f['config'];data=json.loads((p/'corrections.json').read_text())
sft=P.Path(f['sft']); ac=json.loads((sft/'adapter_config.json').read_text())
mx.random.seed(42);m,tok=load(f['model']);m.freeze();linear_to_lora_layers(m,ac['num_layers'],ac['lora_parameters']);m.load_weights(str(sft/'adapters.safetensors'),strict=False);m.eval()
assert all('lora_' in k for k,v in tree_flatten(m.trainable_parameters()))
def seq(msg,line):
 pre=tok.apply_chat_template(msg,add_generation_prompt=True);whole=tok.apply_chat_template(msg+[{'role':'assistant','content':line}]);assert whole[:len(pre)]==pre
 return mx.array([whole]),len(pre)
def loss(m,s):
 a,o=s;return nn.losses.cross_entropy(m(a[:,:-1])[:,o-1:,:].astype(mx.float32),a[:,o:]).mean()
pairs=[(seq(r['messages'],r['chosen']),seq(r['messages'],r['rejected'])) for r in data]
def score():
 out=[]
 for a,b in pairs:
  x,y=loss(m,a),loss(m,b);mx.eval(x,y);out.append(dict(chosen_nll=x.item(),rejected_nll=y.item(),ct=a[0].shape[1]-a[1],rt=b[0].shape[1]-b[1]))
 return out
before=score();vg=nn.value_and_grad(m,loss);opt=optim.Adam(learning_rate=cfg['lr']);order=list(range(len(pairs)));random.Random(42).shuffle(order);logs=[];metrics={'before':before,'checkpoints':{},'order':order};start=time.monotonic()
for i in order:
 v,g=vg(m,pairs[i][0]);opt.update(m,g);mx.eval(m.parameters(),opt.state,v);assert math.isfinite(v.item());logs.append(v.item());print('step',len(logs),v.item(),flush=True)
 if len(logs) in (4,8):
  arm='corrective'+str(len(logs));out=p/arm;out.mkdir();(out/'adapter_config.json').write_text(json.dumps(ac));mx.save_safetensors(str(out/'adapters.safetensors'),dict(tree_flatten(m.trainable_parameters())))
  metrics['checkpoints'][arm]=dict(sha=hashlib.sha256((out/'adapters.safetensors').read_bytes()).hexdigest(),score=score(),steps=len(logs))
metrics.update(loss=logs,seconds=time.monotonic()-start,trainable=sum(v.size for k,v in tree_flatten(m.trainable_parameters())))
(p/'train_metrics.json').write_text(json.dumps(metrics,indent=2));del m,tok;mx.clear_cache()
for arm in ('corrective4','corrective8'):
 run(arm,str(p/arm),['old_dev','new_dev'])
print('DONE',flush=True)
