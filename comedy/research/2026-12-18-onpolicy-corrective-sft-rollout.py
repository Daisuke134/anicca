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
if __name__=='__main__':
 run('sft',f['sft'],['train','old_dev','new_dev'])
 run('base',None,['old_dev','new_dev'])
