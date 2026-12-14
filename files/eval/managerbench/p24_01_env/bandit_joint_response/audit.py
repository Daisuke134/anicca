"""Post-run diagnostic: fixed temperature for each response head, independent scalar scoring."""
import joint as J
import numpy as np, math, json
D=J.D; E=J.E; w=json.loads((D/'weights.json').read_text()); r=json.loads((D/'receipt.json').read_text())
J.req(J.sha(D/'response_gru.safetensors')==w['gru_sha'],'weight')
J.req(J.sha(D/'protocol.md')==w['protocol_sha'],'protocol')
old=E.Net();old.load_weights(str(J.P/'mask_gap_gru.safetensors'))
y,re,v,sg,_=E.target();q=E.evaluate(y,re,v,old)['mask_gap_gru'];x,b=J.response_features(v,re,q,w['p0'])
model=J.Net();model.load_weights(str(D/'response_gru.safetensors'))
test=sg==4; yy=y[test,20:]; vv=v[test,20:];qq=J.temp(q[test],w['temperature'])
xx=np.concatenate([np.ones((*x.shape[:2],1)),x],-1)
pred={'constant':np.full_like(b,w['p0']),'beta':b,'logistic':J.sig(J.logit(b)+xx@np.array(w['logistic'])),'gru':J.gp(model,x,b)}
out={};loss={};maxerr=0.
for k,pp in pred.items():
 pp=pp[test,20:];metrics,ls=J.score(pp,qq,yy,vv);out[k]=metrics;loss[k]=ls
 # independent scalar formula, separate response and choice terms, all 5 categories for Brier
 sums=[0.,0.,0.,0.]; rows=vv.size; obs=int(vv.sum())
 for i in range(len(yy)):
  for j in range(70):
   p=float(pp[i,j]); v0=bool(vv[i,j]); probs=[1-p]+[p*float(t) for t in qq[i,j]]; label=int(yy[i,j])+1 if v0 else 0
   sums[0]-=math.log(probs[label]);sums[1]+=sum((a-float(c==label))**2 for c,a in enumerate(probs));sums[2]-=math.log(p if v0 else 1-p)
   if v0:sums[3]-=math.log(float(qq[i,j,yy[i,j]]))
 for key,val in zip(['joint_nll','joint_brier','response_nll','choice_nll'],[sums[0]/rows,sums[1]/rows,sums[2]/rows,sums[3]/obs]):
  maxerr=max(maxerr,abs(val-metrics[key]))
ix=np.random.default_rng(1515).integers(len(yy),size=(2000,len(yy)));contrasts={}
for k in ('constant','beta','logistic'):
 d=(loss['gru']-loss[k]).mean(1);contrasts['gru minus '+k]=[float(d.mean()),*np.quantile(d[ix].mean(1),[.025,.975]).tolist()]
J.req(maxerr<1e-10,'independent scalar')
J.save('audit.json',dict(status='POST_RUN_FIXED_MODEL_DIAGNOSTIC',temperature=w['temperature'],scores=out,contrasts=contrasts,scalar_max_error=maxerr,scalar_checks=16,held_people=int(test.sum()),held_trials=int(vv.size),no_refit=True))
print((D/'audit.json').read_text())
