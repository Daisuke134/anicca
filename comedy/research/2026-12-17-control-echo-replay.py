# Local-only replay; requires retained authorized inputs and existing checkpoint.
import argparse,json,pathlib,hashlib
from mlx_lm import load,generate
from mlx_lm.sample_utils import make_sampler
import mlx.core as mx
def main():
 a=argparse.ArgumentParser()
 a.add_argument('--freeze',required=True);a.add_argument('--requests',required=True)
 a.add_argument('--base',required=True);a.add_argument('--adapter',required=True)
 x=a.parse_args()
 f=json.loads(pathlib.Path(x.freeze).read_text())
 assert pathlib.Path(x.base).name==f['base_revision']
 for name,d in f['base_files'].items():
  assert hashlib.sha256((pathlib.Path(x.base)/name).read_bytes()).hexdigest()==d
 assert hashlib.sha256((pathlib.Path(x.adapter)/'adapters.safetensors').read_bytes()).hexdigest()==f['adapter_sha256']
 assert hashlib.sha256((pathlib.Path(x.adapter)/'adapter_config.json').read_bytes()).hexdigest()==f['adapter_config_sha256']
 rows=[json.loads(l) for l in pathlib.Path(x.requests).read_text().splitlines()]
 for trained in (False,True):
  model,tok=load(x.base,adapter_path=x.adapter if trained else None)
  for r in rows:
   if r['trained']!=trained:continue
   mx.random.seed(f['seed'])
   prompt=tok.apply_chat_template(r['messages'],tokenize=False,add_generation_prompt=True)
   out=generate(model,tok,prompt=prompt,max_tokens=f['max_tokens'],sampler=make_sampler(temp=f['temperature']),verbose=False)
   print(json.dumps({'trained':trained,'arm':r['arm'],'scene':r['scene'],'exact_match':out==r['output']},ensure_ascii=False))
  del model,tok
if __name__=='__main__':main()
