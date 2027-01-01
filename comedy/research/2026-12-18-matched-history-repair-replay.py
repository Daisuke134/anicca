import pathlib as P,json,time
import mlx.core as mx
from mlx_lm import load,generate
from mlx_lm.sample_utils import make_sampler
p=P.Path.cwd();f=json.loads((p/'freeze.json').read_text())
def call(m,tok,arm,scene,mode,turn,msgs):
 mx.random.seed(f['config']['seed']);t=time.monotonic()
 y=generate(m,tok,prompt=tok.apply_chat_template(msgs,tokenize=False,add_generation_prompt=True),max_tokens=f['config']['max_tokens'],sampler=make_sampler(temp=0.),verbose=False)
 r=dict(arm=arm,scene=scene,history_mode=mode,turn=turn,line=y,messages=msgs.copy(),seconds=time.monotonic()-t,output_tokens=len(tok.encode(y,add_special_tokens=False)))
 with (p/'outputs.jsonl').open('a',encoding='utf8') as w:w.write(json.dumps(r,ensure_ascii=False)+'\n')
 print(arm,scene,mode,turn,repr(y),flush=True);return y
for arm,adapter,mode in f['arms']:
 m,tok=load(f['model'],adapter_path=adapter)
 for r in f['scenes']:
  sys=f['common']+'\n'+r['rule']+'\n'+f['skill']
  if mode=='new':sys+='\n'+f['candidate']
  start=[{'role':'system','content':sys},{'role':'user','content':r['setup'][0]},{'role':'assistant','content':r['setup'][1]}]
  for hm in ['free','clean']:
   msgs=start.copy()
   for i,cue in enumerate(r['cues'],1):
    msgs.append({'role':'user','content':cue})
    if i==1 and hm=='clean':
     # The first input is identical; reuse the first generated turn, not a second inference.
     y=r0
    else:
     y=call(m,tok,arm,r['id'],hm,i,msgs)
     if i==1:r0=y
    if i<3:msgs.append({'role':'assistant','content':y if hm=='free' else r['clean'][i-1]})
 del m,tok;mx.clear_cache()
print('DONE',flush=True)

