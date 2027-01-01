import pathlib as P,json,time
import mlx.core as mx
from mlx_lm import load,generate
from mlx_lm.sample_utils import make_sampler
p=P.Path.cwd();f=json.loads((p/'freeze.json').read_text())
for arm,adapter,mode in f['arms']:
 m,tok=load(f['model'],adapter_path=adapter)
 for r in f['scenes']:
  sys=f['common']+'\n'+r['rule']
  if mode!='none':sys+='\n'+f['skill']
  if mode=='new':sys+='\n'+f['candidate']
  msgs=[{'role':'system','content':sys},{'role':'user','content':r['setup'][0]},{'role':'assistant','content':r['setup'][1]}]
  for i,cue in enumerate(r['cues'],1):
   msgs.append({'role':'user','content':cue})
   prompt=tok.apply_chat_template(msgs,tokenize=False,add_generation_prompt=True)
   mx.random.seed(f['config']['seed']);t=time.monotonic()
   y=generate(m,tok,prompt=prompt,max_tokens=f['config']['max_tokens'],sampler=make_sampler(temp=0.),verbose=False)
   rec=dict(arm=arm,scene=r['id'],turn=i,cue=cue,line=y,messages=msgs.copy(),seconds=time.monotonic()-t,output_tokens=len(tok.encode(y,add_special_tokens=False)))
   with (p/'outputs.jsonl').open('a',encoding='utf8') as w:w.write(json.dumps(rec,ensure_ascii=False)+'\n')
   print(arm,r['id'],i,repr(y),flush=True)
   msgs.append({'role':'assistant','content':y})
 del m,tok;mx.clear_cache()
print('DONE',flush=True)
