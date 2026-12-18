import pathlib as P,json,time,sys,hashlib
from mlx_lm import load,generate
from mlx_lm.sample_utils import make_sampler
import mlx.core as mx
p=P.Path.cwd();f=json.loads((p/'freeze.json').read_text()); arm=sys.argv[1]
model,tok=load(f['model'],adapter_path=str(p/'adapter') if arm=='sft' else None)
for r in f['split']['dev']:
 name,rule,h1,h2,cue,plan,chosen,rejected=r
 for skill in (False,True):
  msg=[{'role':'system','content':f['common']+('\n'+f['skill'] if skill else '')+'\n架空の'+name+'販売窓口。'+rule+'\n舞台裏の行動案：'+plan},{'role':'user','content':h1},{'role':'assistant','content':h2},{'role':'user','content':cue}]
  prompt=tok.apply_chat_template(msg,tokenize=False,add_generation_prompt=True)
  t=time.monotonic();out=generate(model,tok,prompt=prompt,max_tokens=100,sampler=make_sampler(temp=0.0),verbose=False)
  rec=dict(arm=arm,scene=name,skill=skill,line=out,seconds=time.monotonic()-t,messages=msg)
  with (p/'outputs.jsonl').open('a',encoding='utf8') as w:w.write(json.dumps(rec,ensure_ascii=False)+'\n')
  print(arm,name,skill,out,flush=True)

