import pathlib as P,json,random,hashlib,time,math
import mlx.core as mx,mlx.nn as nn,mlx.optimizers as optim
from mlx.utils import tree_flatten
from mlx_lm import load
from mlx_lm.tuner.utils import linear_to_lora_layers
from rollout import run
p=P.Path.cwd();f=json.loads((p/'freeze.json').read_text());ref=P.Path(f['corrective']);ac=json.loads((ref/'adapter_config.json').read_text())
roll=[json.loads(l) for l in (p/'outputs.jsonl').read_text().splitlines()];assert len(roll)==12 and all(r['split']=='train' for r in roll)
scenes={s['id']:s for s in f['train']}
pairs=[]
for r in roll:
 if r['turn']==1:continue
 s=scenes[r['scene']];actual=r['messages'];clean=[x.copy() for x in actual]
 # setup assistant is index 2, subsequent assistant lines at 4,6
 for j in range(r['turn']-1):clean[4+2*j]['content']=s['teacher'][j]
 pairs.append(dict(scene=r['scene'],turn=r['turn'],actual=actual,clean=clean,chosen=s['teacher'][r['turn']-1],failed=r['line']))
(p/'pairs.json').write_text(json.dumps(pairs,ensure_ascii=False,indent=2))
metrics={}
for arm,history in [('teacher','clean'),('mixed','actual')]:
 mx.random.seed(42);m,tok=load(f['model']);m.freeze();linear_to_lora_layers(m,ac['num_layers'],ac['lora_parameters']);m.load_weights(str(ref/'adapters.safetensors'),strict=False);m.eval()
 assert all('lora_' in k for k,v in tree_flatten(m.trainable_parameters()))
 def seq(msg,line):
  pre=tok.apply_chat_template(msg,add_generation_prompt=True);whole=tok.apply_chat_template(msg+[{'role':'assistant','content':line}]);assert whole[:len(pre)]==pre
  return mx.array([whole]),len(pre)
 def loss(m,s):
  a,o=s;return nn.losses.cross_entropy(m(a[:,:-1])[:,o-1:,:].astype(mx.float32),a[:,o:]).mean()
 data=[seq(r[history],r['chosen']) for r in pairs]
 order=list(range(len(data)));random.Random(42).shuffle(order)
 opt=optim.Adam(learning_rate=f['config']['lr']);vg=nn.value_and_grad(m,loss);logs=[];start=time.monotonic()
 def avg():
  z=[loss(m,d) for d in data];mx.eval(*z);return sum(x.item() for x in z)/len(z)
 before=avg()
 for i in order:
  v,g=vg(m,data[i]);opt.update(m,g);mx.eval(m.parameters(),opt.state,v);assert math.isfinite(v.item());logs.append(v.item());print(arm,len(logs),v.item(),flush=True)
 out=p/arm;out.mkdir();(out/'adapter_config.json').write_text(json.dumps(ac));mx.save_safetensors(str(out/'adapters.safetensors'),dict(tree_flatten(m.trainable_parameters())))
 metrics[arm]=dict(steps=len(logs),target_tokens=sum(a.shape[1]-o for a,o in data),input_tokens=sum(o for a,o in data),order=order,loss=logs,nll_before=before,nll_after=avg(),seconds=time.monotonic()-start,sha=hashlib.sha256((out/'adapters.safetensors').read_bytes()).hexdigest(),trainable=sum(v.size for k,v in tree_flatten(m.trainable_parameters())))
 (p/'train_metrics.json').write_text(json.dumps(metrics,indent=2));del m,tok;mx.clear_cache()
print('TRAIN DONE',flush=True)
