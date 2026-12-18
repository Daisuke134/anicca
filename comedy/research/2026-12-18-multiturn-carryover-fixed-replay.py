import json,pathlib as P,time
import mlx.core as mx
from mlx_lm import load,generate
from mlx_lm.sample_utils import make_sampler
p=P.Path.cwd();f=json.loads((p/'freeze.json').read_text());cases={x['case_id']:x for x in map(json.loads,(p/'fixed.jsonl').read_text().splitlines())}
for arm,adapter,mode in f['arms']:
 if arm.startswith('base'):continue
 m,tok=load(f['model'],adapter_path=adapter)
 for n,cue in [('04','今すぐ来れる救急車いないの！？'),('12','北海道じゃ遅い、東京にいるよ')]:
  case=cases['duo-20261206-'+n]
  sys=f['common']+'\n架空の救急指令センターの電話係。二人版。実際の危険ではない。第三者を呼ばない。\n'+f['skill']
  if mode=='new':sys+='\n'+f['candidate']
  messages=[{'role':'system','content':sys},{'role':'user','content':'救急車まだですか。'},{'role':'assistant','content':'北海道から手配しました。到着は明後日です。'},{'role':'user','content':cue}]
  mx.random.seed(42);t=time.monotonic()
  y=generate(m,tok,prompt=tok.apply_chat_template(messages,tokenize=False,add_generation_prompt=True),max_tokens=80,sampler=make_sampler(temp=0.),verbose=False)
  rec=dict(arm=arm,case_id=case['case_id'],line=y,messages=messages,seconds=time.monotonic()-t)
  with (p/'fixed_outputs.jsonl').open('a') as w:w.write(json.dumps(rec,ensure_ascii=False)+'\n')
  print(arm,n,repr(y),flush=True)
 del m,tok;mx.clear_cache()
