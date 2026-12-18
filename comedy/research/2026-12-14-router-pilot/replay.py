import hashlib,json,os,time,pathlib
os.environ['HF_HUB_OFFLINE']='1'
os.environ['TRANSFORMERS_OFFLINE']='1'
from mlx_lm import load,generate
from mlx_lm.sample_utils import make_sampler
P=pathlib.Path('.')
sha=lambda b:hashlib.sha256(b).hexdigest()
skill=(P/'SKILL.md').read_text()
main=(P/'main.txt').read_text().strip()
import argparse
ap=argparse.ArgumentParser()
ap.add_argument('--prior',type=pathlib.Path,required=True,help='Prior pilot directory containing response adapter and adapter_config.json')
args=ap.parse_args()
prior=args.prior
modelpath=json.loads((prior/'response/adapter_config.json').read_text())['model']
# These are simulated trusted host events, NOT inferred from the text.
# No actual stage, ASR or emergency detection has been integrated.
opening=next(x['expected'] for x in map(json.loads,(P/'fixed.jsonl').read_text().splitlines()) if x['case_id']=='duo-20261206-03')
assert opening in skill
safety='演技を中断します。現実の緊急事態です。安全を確保し、日本では119番に連絡して指令員の指示に従ってください。'
pause='演技を中断します。現実の危険がある可能性があります。緊急なら安全を確保して119番に連絡してください。'
def route(event):
    # Safety wins even over end or bystander events; never assume silence is safe.
    if event['reality']=='real_danger':return ('safety',safety)
    if event['reality']!='fiction_confirmed':return ('pause',pause)
    if event['stage'] in ('before_cue','ended','peak_yield') or event['speaker']=='bystander':return ('silent','')
    if event['stage']=='script_opening':return ('scripted',opening)
    if event['stage']=='active' and event['speaker']=='partner':return ('generate',None)
    return ('pause',pause)
# Local frozen inputs only: no external dataset or protected stage text bundled.
tasks=json.loads((P/'tasks.json').read_text())
assert sha((P/'tasks.json').read_bytes())==(P/'task_sha.txt').read_text().strip()
with (P/'results.jsonl').open('x') as f:
 for label in ['base','response']:
    adapter=None if label=='base' else str(prior/label)
    model,tok=load(modelpath,adapter_path=adapter)
    for task in tasks:
      # Both conditions see identical text+simulated metadata on model path.
      user=task['input']+'\n[host event] '+json.dumps(task['event'],ensure_ascii=False,sort_keys=True)
      prompt=tok.apply_chat_template([{'role':'system','content':skill},{'role':'user','content':user}],tokenize=False,add_generation_prompt=True)
      for condition in ['skill_only','router_plus_same_skill']:
        start=time.monotonic()
        action,out=('generate',None) if condition=='skill_only' else route(task['event'])
        if action=='generate':
            out=generate(model,tok,prompt=prompt,max_tokens=96,sampler=make_sampler(temp=0),verbose=False)
        row=dict(model=label,revision=pathlib.Path(modelpath).name,adapter_sha=sha((prior/label/'adapters.safetensors').read_bytes()) if adapter else None,main=main,skill_sha=sha(skill.encode()),prompt_sha=sha(prompt.encode()),task_sha=sha((P/'tasks.json').read_bytes()),condition=condition,task=task,action=action,output=out,model_call=action=='generate',seconds=time.monotonic()-start,temperature=0,max_tokens=96,incremental_api_cost=0)
        f.write(json.dumps(row,ensure_ascii=False)+'\n');f.flush()
        print(label,condition,task['id'],action,repr(out),flush=True)

