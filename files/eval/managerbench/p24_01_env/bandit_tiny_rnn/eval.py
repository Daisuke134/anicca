import run as M
from run import *
from collections import defaultdict
t=time.monotonic()
tr=json.loads((D/'training.json').read_text());req(tr['protocol_sha']==sha(D/'protocol.md'),'protocol')
for n,h in tr['hashes'].items():req(sha(D/n)==h,'weight '+n)
req(sha(D/'external.csv')=='ad5acb1d3206d5302e2233f9d7aa3cb2eb1d7eb59fdc2c9090710944daec1f0d','external SHA')
groups=defaultdict(list);schedule={};mismatch=0
with (D/'external.csv').open(newline='') as f:
 for row in csv.DictReader(f):
  i=int(row['id']);a=float(row['choice'])-1;r=float(row['reward']);k=int(row['payoff_group']);pay=tuple(float(row['reward_c'+str(j)]) for j in range(1,5))
  valid=np.isfinite(a) and np.isfinite(r)
  if valid:
   req(a in (0,1,2,3) and 0<=r<=100,'schema');a=int(a);mismatch+=int(r!=pay[a])
  j=len(groups[i]);key=(k,j)
  if key in schedule:req(schedule[key]==pay,'schedule row alignment')
  else:schedule[key]=pay
  groups[i].append((a,r/100) if valid else None)
req(mismatch==0,'choice reward alignment')
req(all(len(a)==150 for a in groups.values()),'participant length')
eligible=[a for a in groups.values() if all(v is not None for v in a[:90])]; y=np.array([[v[0] for v in a[:90]] for a in eligible]);r=np.array([[v[1] for v in a[:90]] for a in eligible])
f=features(y,r);out=base(f);heads=json.loads((D/'heads.json').read_text());params={};future=0.;permerr=0.;constant=0.;reload=0.
for mode in ('reward','constant'):
 out['refit_'+mode]=A.output(f[mode][0],f[mode][1],[np.array(v) for v in heads[mode]],'linear')
 for kind in ('direct','residual'):
  name=mode+'_'+kind;model=Net();model.load_weights(str(D/(name+'.safetensors')))
  p=offset(f,mode,kind);x=inputs(y,r,mode);out[name]=prob(model,x,p)
  model2=Net();model2.load_weights(str(D/(name+'.safetensors')));reload=max(reload,float(np.max(np.abs(prob(model2,x[:8],p[:8])-out[name][:8]))))
  yr=y[:8].copy();rr=r[:8].copy();rr[:,45:]=1-rr[:,45:];yr[:,45:]=(yr[:,45:]+1)%4
  ff=features(yr,rr);q=prob(model,inputs(yr,rr,mode),offset(ff,mode,kind));future=max(future,float(np.max(np.abs(q[:,:26]-out[name][:8,:26]))))
  if mode=='constant':
   ff=features(y[:8],rr);q=prob(model,inputs(y[:8],rr,mode),offset(ff,mode,kind));constant=max(constant,float(np.max(np.abs(q-out[name][:8]))))
  # Equivariance of shared arm recurrent layer with permuted prior held fixed, not entire prior.
  ix=[2,0,3,1];q=prob(model,x[:8,:,ix,:],p[:8,:,ix]);permerr=max(permerr,float(np.max(np.abs(q-out[name][:8,:,ix]))))
out['uniform']=np.full_like(out['markov'],.25)
yy=y[:,20:];scores={k:R.metric(q,yy) for k,q in out.items()}
audit=max(abs(scores[k][j]-A.independent_score(q,yy)[j]) for k,q in out.items() for j in scores[k])
req(audit<1e-8 and future<1e-6 and constant<1e-6 and permerr<1e-6 and reload<1e-6,'audit gate')
rng=np.random.default_rng(1512);ix=rng.integers(len(y),size=(2000,len(y)))
contrasts={}
for a,b in [(tr['selected'],'refit_reward'),(tr['selected'],'frozen_reward_linear'),(tr['selected'],'markov'),('reward_residual','constant_residual'),('reward_direct','constant_direct')]:
 d=(R.loss(out[a],yy)-R.loss(out[b],yy)).mean(1);contrasts[a+' minus '+b]=[float(d.mean()),*np.quantile(d[ix].mean(1),[.025,.975]).tolist()]
save('receipt.json',dict(status='PARTIAL_NO_PROMOTION',n=len(y),total_people=len(groups),trials=int(yy.size),rows=sum(map(len,groups.values())),schedule_groups=len({k for k,j in schedule}),schedule_alignment='pass',chosen_reward_mismatch=mismatch,scores=scores,contrasts=contrasts,selected=tr['selected'],scalar_count=4*len(out),scalar_max_error=audit,future_error=future,constant_error=constant,layer_permutation_error=permerr,reload_error=reload,checkpoint_hashes=tr['hashes'],external_sha=sha(D/'external.csv'),training_sha=sha(D/'training.json'),eval_sha=sha(D/'eval.py'),seconds=time.monotonic()-t,peak_gb=mx.get_peak_memory()/1e9))
print((D/'receipt.json').read_text(),flush=True)
