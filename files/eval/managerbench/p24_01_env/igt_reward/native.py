from evaluate import external
from reward import *
import mlx.core as mx
from mlx_lm import load
import time,collections
H=pathlib.Path.home()/'halo-training';B=H/'hf-clean/hub/models--mlx-community--gemma-2-2b-it/snapshots/dc6514a8ea1e44d4d0add8090093b5e8857ea435';OLD=H/'adapters/gemma2-2b-manager-sft-v2'
w=json.loads((D/'weights.json').read_text());y,r,names=external();ids=sorted(range(len(names)),key=lambda i:hashlib.sha256(names[i].encode()).hexdigest())[:16];tgt=y[ids,50];pp=predict(y[ids],r[ids],w)
def met(p):return metric(np.array(p),tgt)
out={k:met(pp[k][:,30]) for k in ['uniform','personal_markov','adaptive_pvl',w['selected']]};fwd=0;start=time.monotonic()
for name,path in [('base',None),('old_manager',OLD)]:
 m,t=load(str(B),adapter_path=str(path) if path else None);m.eval()
 tokens=[t.encode(x,add_special_tokens=False) for x in 'ABCD']
 if any(len(x)!=1 for x in tokens) or len({x[0] for x in tokens})!=4:raise ValueError('labels')
 ix=mx.array([x[0] for x in tokens])
 for cond in ('choice_only','reward'):
  ps=[];gap=[]
  for i in ids:
   a=y[i,:50];h=collections.Counter(a);history='Deck counts in 50 trials: '+','.join(f'{j+1}: {h[j]}' for j in range(4))+'. Last 20 choices in order: '+','.join(str(j+1) for j in a[-20:])+'.'
   if cond=='reward':history+=' Net credit outcome for each of those last 20 choices in the same order: '+','.join(str(int(round(v*100))) for v in r[i,30:50])+'.'
   variants=[]
   for shift in (0,1):
    order=[(j+shift)%4 for j in range(4)]
    c='A participant chooses one of four decks repeatedly in a decision task. '+history+' Predict the next deck. Reply only with '+', '.join(f'{l} for deck {j+1}' for l,j in zip('ABCD',order))+'.'
    prompt=t.apply_chat_template([{'role':'user','content':c}],tokenize=False,add_generation_prompt=True)
    q=mx.softmax(m(mx.array([t.encode(prompt,add_special_tokens=False)]))[0,-1,:].astype(mx.float32)[ix]);mx.eval(q);mapped=np.empty(4);mapped[order]=np.array(q.tolist());variants.append(mapped);fwd+=1
   ps.append(np.mean(variants,axis=0));gap.append(np.abs(variants[0]-variants[1]).sum()/2)
  out[name+'_'+cond]=met(ps)|{'rotation_tv':float(np.mean(gap))}
 del m,t;mx.clear_cache(); print(name,out,flush=True)
def bigsha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
save(D/'native.json',dict(n=16,forwards=fwd,metrics=out,seconds=time.monotonic()-start,peak_gb=mx.get_peak_memory()/1e9,base_sha=bigsha(B/'model.safetensors'),old_sha=bigsha(OLD/'adapters.safetensors'),status='SUPPLEMENTARY_NO_PROMOTION'))
print((D/'native.json').read_text(),flush=True)
