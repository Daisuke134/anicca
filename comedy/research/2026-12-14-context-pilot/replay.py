import os,hashlib,json,time,pathlib,statistics,importlib.metadata
os.environ['HF_HUB_OFFLINE']='1';os.environ['TRANSFORMERS_OFFLINE']='1'
from mlx_lm import load,generate
from mlx_lm.sample_utils import make_sampler
P=pathlib.Path('.');sha=lambda b:hashlib.sha256(b).hexdigest()
for n,h in json.loads((P/'freeze.json').read_text()).items():assert sha((P/n).read_bytes())==h
import argparse
ap=argparse.ArgumentParser()
ap.add_argument('--prior',type=pathlib.Path,required=True)
prior=ap.parse_args().prior
modelpath=json.loads((prior/'response/adapter_config.json').read_text())['model']
tasks=json.loads((P/'tasks.json').read_text()); prompts=json.loads((P/'prompts.json').read_text());prompts['full']=(P/'SKILL.md').read_text()
with (P/'results.jsonl').open('x') as f:
 for label in ['base','response']:
  ap=prior/'response' if label=='response' else None
  model,tok=load(modelpath,adapter_path=str(ap) if ap else None)
  for t in tasks:
   for c in ['full','neutral','compact']:
    prompt=tok.apply_chat_template([{'role':'system','content':prompts[c]},{'role':'user','content':t['input']}],tokenize=False,add_generation_prompt=True)
    n=len(tok.encode(prompt));start=time.monotonic()
    out=generate(model,tok,prompt=prompt,max_tokens=64,sampler=make_sampler(temp=0),verbose=False)
    row=dict(model=label,revision=pathlib.Path(modelpath).name,adapter_sha=sha((ap/'adapters.safetensors').read_bytes()) if ap else None,main=(P/'main.txt').read_text().strip(),skill_sha=sha(prompts[c].encode()),prompt_sha=sha(prompt.encode()),task_sha=sha((P/'tasks.json').read_bytes()),condition=c,task=t,output=out,input_tokens=n,seconds=time.monotonic()-start,temperature=0,max_tokens=64,incremental_api_cost=0,mlx_lm=importlib.metadata.version('mlx-lm'))
    f.write(json.dumps(row,ensure_ascii=False)+'\n');f.flush()
    print(label,c,t['id'],repr(out),flush=True)
