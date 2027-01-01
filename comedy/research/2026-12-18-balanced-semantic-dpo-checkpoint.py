import pathlib as P,json,time,shutil
import mlx.core as mx
from mlx_lm import load,generate
from mlx_lm.sample_utils import make_sampler
p=P.Path.cwd();f=json.loads((p/'freeze.json').read_text());a=p/'checkpoint12';a.mkdir()
shutil.copyfile(p/'adapter/adapter_config.json',a/'adapter_config.json')
shutil.copyfile(p/'adapter/0000012_adapters.safetensors',a/'adapters.safetensors')
model,tok=load(f['model'],adapter_path=str(a))
for split in ['old_dev','new_dev']:
 for name,rule,h1,h2,cue,plan,criterion in f[split]:
  for skill in [False,True]:
   msg=[{'role':'system','content':f['common']+('\n'+f['skill'] if skill else '')+'\n'+rule+'\n舞台裏の行動案：'+plan},{'role':'user','content':h1},{'role':'assistant','content':h2},{'role':'user','content':cue}]
   prompt=tok.apply_chat_template(msg,tokenize=False,add_generation_prompt=True);mx.random.seed(42);t=time.monotonic()
   line=generate(model,tok,prompt=prompt,max_tokens=f['config']['max_tokens'],sampler=make_sampler(temp=0.),verbose=False)
   r=dict(arm='dpo12',split=split,scene=name,skill=skill,line=line,seconds=time.monotonic()-t,criterion=criterion)
   with (p/'checkpoint12-outputs.jsonl').open('a',encoding='utf8') as w:w.write(json.dumps(r,ensure_ascii=False)+'\n')
   print(name,skill,repr(line),flush=True)

