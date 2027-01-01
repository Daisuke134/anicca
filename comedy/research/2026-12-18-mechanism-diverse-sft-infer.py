import pathlib as P,json,time
from mlx_lm import load,generate
from mlx_lm.sample_utils import make_sampler
import mlx.core as mx
p=P.Path.cwd();f=json.loads((p/'freeze.json').read_text())
for arm,adapter in [('base',None),('old20',f['old20']),('diverse20',str(p/'adapter'))]:
 model,tok=load(f['model'],adapter_path=adapter)
 for split in ['old_dev','new_dev']:
  for name,rule,h1,h2,cue,plan,criterion in f[split]:
   for skill in [False,True]:
    msg=[{'role':'system','content':f['common']+('\n'+f['skill'] if skill else '')+'\n'+rule+'\n舞台裏の行動案：'+plan},{'role':'user','content':h1},{'role':'assistant','content':h2},{'role':'user','content':cue}]
    prompt=tok.apply_chat_template(msg,tokenize=False,add_generation_prompt=True)
    mx.random.seed(42);t=time.monotonic()
    out=generate(model,tok,prompt=prompt,max_tokens=100,sampler=make_sampler(temp=0.,top_p=.9),verbose=False)
    rec=dict(arm=arm,split=split,scene=name,skill=skill,line=out,seconds=time.monotonic()-t,criterion=criterion)
    with (p/'outputs.jsonl').open('a',encoding='utf8') as w:w.write(json.dumps(rec,ensure_ascii=False)+'\n')
    print(arm,split,name,skill,repr(out),flush=True)
 del model,tok;mx.clear_cache()
