import pathlib as P,json,time,hashlib,re,shutil
from mlx_lm import load,generate
from mlx_lm.sample_utils import make_sampler
import mlx.core as mx
p=P.Path.cwd();f=json.loads((p/'freeze.json').read_text())
prev=P.Path.home()/'comedy-cycle-20261218-contrastive-hO01q6'
assert (p/'train.exit').read_text().strip()=='0'
vals=[(int(i),float(l)) for i,l in re.findall(r'Iter (\d+): Val loss ([\d.]+)',(p/'train.log').read_text()) if int(i)>1]
best=min(vals,key=lambda x:(x[1],x[0]))[0];print('VALIDATION SELECTED',best,vals,flush=True)
for step in range(5,31,5):
 a=p/'adapter'/f'{step:07d}_adapters.safetensors';assert a.is_file()
 z=p/f'ckpt{step}';z.mkdir(exist_ok=True);shutil.copyfile(p/'adapter/adapter_config.json',z/'adapter_config.json')
 (z/'adapters.safetensors').symlink_to(a)
arms={'base':None,'early':str(p/f'ckpt{best}'),'rerun30':str(p/'ckpt30'),'previous30':str(prev/'adapter')}
assert not (p/'outputs.jsonl').exists()
for arm,adapter in arms.items():
 model,tok=load(f['model'],adapter_path=adapter)
 for row in f['new_dev']:
  name,rule,h1,h2,cue,plan,criterion=row
  modes=[(False,0.,42),(True,0.,42)]
  if arm!='previous30':modes.extend([(True,.8,42),(True,.8,43)])
  for skill,temp,seed in modes:
   msg=[{'role':'system','content':f['common']+('\n'+f['skill'] if skill else '')+'\n'+rule+'\n舞台裏の行動案：'+plan},{'role':'user','content':h1},{'role':'assistant','content':h2},{'role':'user','content':cue}]
   prompt=tok.apply_chat_template(msg,tokenize=False,add_generation_prompt=True)
   mx.random.seed(seed);t=time.monotonic()
   out=generate(model,tok,prompt=prompt,max_tokens=100,sampler=make_sampler(temp=temp,top_p=.9),verbose=False)
   rec=dict(arm=arm,scene=name,skill=skill,temp=temp,seed=seed,line=out,seconds=time.monotonic()-t,criterion=criterion)
   with (p/'outputs.jsonl').open('a',encoding='utf8') as w:w.write(json.dumps(rec,ensure_ascii=False)+'\n')
   print(arm,name,skill,temp,seed,repr(out),flush=True)
 del model,tok
 mx.clear_cache()
