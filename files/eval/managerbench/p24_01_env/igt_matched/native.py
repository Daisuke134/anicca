import pathlib,hashlib,json,csv,io,zipfile,math,collections,time
import numpy as np
import mlx.core as mx
from mlx_lm import load
D=pathlib.Path(__file__).resolve().parent
H=pathlib.Path.home()/'halo-training'
B=H/'hf-clean/hub/models--mlx-community--gemma-2-2b-it/snapshots/dc6514a8ea1e44d4d0add8090093b5e8857ea435'
OLD=H/'adapters/gemma2-2b-manager-sft-v2'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
r=json.loads((D/'receipt.json').read_text());w=json.loads((D/'weights.json').read_text())
if sha(D/'source.zip')!=r['source_sha'] or sha(D/'weights.json')!=r['weights_sha']:raise ValueError('digest')
z=zipfile.ZipFile(D/'source.zip')
def rows(k,n):return list(csv.reader(io.StringIO(z.read(f'IGTdataSteingroever2014/{k}_{n}.csv').decode())))[1:]
rs=[]
for n in (95,100,150):
 for i,(ix,c) in enumerate(zip(rows('index',n),rows('choice',n))):
  if ix[1] in ['Wood','Steingroever2011']:rs.append((ix[1],n,i,[int(v)-1 for v in c[1:91]]))
def key(r):return hashlib.sha256(str(r[:3]).encode()).hexdigest()
selected=[];donors=[]
for s in ('Wood','Steingroever2011'):
 a=sorted([r for r in rs if r[0]==s],key=key)
 selected+=a[:8];donors+=a[8:16]
def met(p,y):
 p=np.array(p);y=np.array(y)
 return dict(nll=float(-np.log(p[np.arange(len(y)),y]).mean()),brier=float(((p-np.eye(4)[y])**2).sum(1).mean()),accuracy=float((p.argmax(1)==y).mean()))
def pm(a):
 a=a[:50];last=a[-1];c=collections.Counter(v for u,v in zip(a,a[1:]) if u==last);return [(c[j]+4*w['markov'][last][j])/(sum(c.values())+4) for j in range(4)]
y=[r[3][50] for r in selected];out={'uniform':met([[.25]*4]*16,y),'personal_markov':met([pm(r[3]) for r in selected],y)}
start=time.monotonic();fwd=0
for name,path in [('base',None),('old_manager',OLD)]:
 m,t=load(str(B),adapter_path=str(path) if path else None);m.eval()
 tokens=[t.encode(x,add_special_tokens=False) for x in 'ABCD']
 if any(len(x)!=1 for x in tokens) or len({x[0] for x in tokens})!=4:raise ValueError('labels')
 ix=mx.array([x[0] for x in tokens])
 for cond in ('own','donor','none'):
  pp=[];gap=[]
  for r,d in zip(selected,donors):
   a=(r if cond=='own' else d)[3][:50];h=collections.Counter(a); history='No past choices provided.' if cond=='none' else ('Deck counts in 50 trials: '+', '.join(f'{j+1}: {h[j]}' for j in range(4))+'. Last 20 choices in order: '+','.join(str(j+1) for j in a[-20:])+'.')
   variants=[]
   for shift in (0,1):
    order=[(j+shift)%4 for j in range(4)]
    c='A participant chooses one of four decks repeatedly in a decision task. '+history+' Predict the next deck. Reply only with '+', '.join(f'{l} for deck {j+1}' for l,j in zip('ABCD',order))+'.'
    prompt=t.apply_chat_template([{'role':'user','content':c}],tokenize=False,add_generation_prompt=True)
    q=mx.softmax(m(mx.array([t.encode(prompt,add_special_tokens=False)]))[0,-1,:].astype(mx.float32)[ix]);mx.eval(q);q=np.array(q.tolist()); mapped=np.empty(4);mapped[order]=q;variants.append(mapped);fwd+=1
   pp.append(np.mean(variants,axis=0));gap.append(np.abs(variants[0]-variants[1]).sum()/2)
  out[name+'_'+cond]=met(pp,y)|{'rotation_tv':float(np.mean(gap))}
 del m,t
 mx.clear_cache()
 print(name,out,flush=True)
receipt=dict(n=16,forwards=fwd,metrics=out,seconds=time.monotonic()-start,peak_gb=mx.get_peak_memory()/1e9,base_sha=sha(B/'model.safetensors'),old_sha=sha(OLD/'adapters.safetensors'),status='EXPLORATORY_NO_PROMOTION',selection='metadata hash; pre-fixed supplementary after CPU, no refit')
(D/'native.json').write_text(json.dumps(receipt,indent=2)+'\n');print(receipt,flush=True)
