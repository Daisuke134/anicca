import pathlib as P,json,time
import mlx.core as mx
from mlx_lm import load,generate
from mlx_lm.sample_utils import make_sampler
p=P.Path.cwd();f=json.loads((p/'freeze.json').read_text())
def run(arm,adapter,split,skill):
 m,tok=load(f['model'],adapter_path=adapter)
 for r in f[split]:
  sys=f['common']+'\n'+r['rule']+ ('\n'+f['skill'] if skill else '')
  msgs=[{'role':'system','content':sys},{'role':'user','content':r['setup'][0]},{'role':'assistant','content':r['setup'][1]}]
  for i,cue in enumerate(r['cues'],1):
   msgs.append({'role':'user','content':cue});mx.random.seed(42);t=time.monotonic()
   y=generate(m,tok,prompt=tok.apply_chat_template(msgs,tokenize=False,add_generation_prompt=True),max_tokens=80,sampler=make_sampler(temp=0.),verbose=False)
   rec=dict(arm=arm,split=split,skill=skill,scene=r['id'],turn=i,line=y,messages=msgs.copy(),seconds=time.monotonic()-t,output_tokens=len(tok.encode(y,add_special_tokens=False)))
   with (p/'outputs.jsonl').open('a') as w:w.write(json.dumps(rec,ensure_ascii=False)+'\n')
   print(arm,split,skill,r['id'],i,repr(y),flush=True)
   msgs.append({'role':'assistant','content':y})
 del m,tok;mx.clear_cache()
if __name__=='__main__':run('reference',f['corrective'],'train',True)
