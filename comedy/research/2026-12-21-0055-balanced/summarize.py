import pathlib,json,hashlib,statistics,re,subprocess
p=pathlib.Path(__file__).parent
def read(n):return json.loads((p/n).read_text())
def write(n,o):(p/n).write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n')
def sha(n):return hashlib.sha256((p/n).read_bytes()).hexdigest()
a=[json.loads(l) for l in (p/'outputs.jsonl').read_text().splitlines()]
assert (p/'run.exit').read_text().strip()=='0' and len(a)==152,len(a)
arms=['base','boke_only','tsukkomi_only','balanced']
for i in set(x['id'] for x in a):
 r=[x for x in a if x['id']==i];assert len(r)==4 and len(set(x['input_sha'] for x in r))==1
m=read('train_metrics.json')
for arm in arms[1:]:
 assert m[arm]['steps']==24 and sha(arm+'/adapters.safetensors')==m[arm]['sha']
stats={}
for arm in arms:
 stats[arm]={}
 for split in sorted(set(x['split'] for x in a)):
  r=[x for x in a if x['arm']==arm and x['split']==split]
  stats[arm][split]=dict(n=len(r),nll=statistics.mean(x['nll'] for x in r),repeat=sum(bool(re.search(r'(.{3,}?)\1\1',x['response'])) for x in r),seconds=sum(x['seconds'] for x in r))
write('metrics.json',stats)
print(json.dumps(stats,ensure_ascii=False))
for x in a:
 if x['split'] in ('fresh_boke','fresh_tsukkomi','fresh_boke_full','fresh_tsukkomi_full'):print(x['arm'],x['id'],repr(x['response']))
print('TRAIN',json.dumps({k:{x:v[x] for x in ('steps','seconds','sha','trainable')} for k,v in m.items()}))
