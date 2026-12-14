import pathlib,sys,json,time,hashlib,math
import numpy as np
import mlx.core as mx
D=pathlib.Path(__file__).resolve().parent
P=D.parent/'bandit-joint-response-20261215'
sys.path.insert(0,str(P))
import joint as J
E=J.E
def req(x,msg):
 if not x: raise ValueError(msg)
def ap_auc(p,y):
 p=np.asarray(p).ravel();y=np.asarray(y,bool).ravel()
 order=np.argsort(-p,kind='stable');s=p[order];z=y[order]
 ends=np.flatnonzero(np.r_[s[1:]!=s[:-1],True]);tp=np.cumsum(z)[ends];fp=ends+1-tp
 pos=int(y.sum());neg=len(y)-pos
 req(pos>0 and neg>0,'both classes')
 rec=tp/pos;precision=tp/(ends+1);fpr=fp/neg
 ap=float(np.sum(np.diff(np.r_[0,rec])*precision))
 auc=float(np.sum(np.diff(np.r_[0,fpr])*(np.r_[0,rec][:-1]+rec)/2))
 # Independent tie-aware concordance, and threshold-by-threshold AP check from counts
 groups={}
 for a,b in zip(p,y):
  c=groups.setdefault(float(a),[0,0]);c[int(b)]+=1
 below=0;wins=0.;tp2=fp2=0;ap2=0.
 for _,(n0,n1) in sorted(groups.items()):
  wins+=n1*(below+.5*n0);below+=n0
 for _,(n0,n1) in sorted(groups.items(),reverse=True):
  tp2+=n1;fp2+=n0;ap2+=n1/pos*tp2/(tp2+fp2)
 req(abs(auc-wins/(pos*neg))<1e-10 and abs(ap-ap2)<1e-10,'AP/AUC independent')
 k=.1*len(y);ix=int(math.ceil(k))-1;threshold=s[ix];above=p>threshold;tie=p==threshold
 cap=(y[above].sum()+y[tie].sum()*(k-above.sum())/tie.sum())/pos
 return ap,auc,float(cap)
def markov(v,tr,p0):
 n,t=v.shape; pop=np.zeros((2,2))
 for j in range(1,t):
  np.add.at(pop,(v[tr,j-1].astype(int),v[tr,j].astype(int)),1)
 prior=(pop[:,1]+1)/(pop.sum(1)+2);cnt=np.zeros((n,2,2));out=np.full((n,t),p0);i=np.arange(n)
 for j in range(1,t):
  prev=v[:,j-1].astype(int);cur=v[:,j].astype(int)
  row=cnt[i,prev];out[:,j]=(row[:,1]+20*prior[prev])/(row.sum(1)+20)
  cnt[i,prev,cur]+=1
 return out,prior.tolist()
def metric(p,v):
 y=~v;s=1-p;ap,auc,capture=ap_auc(s,y)
 nll=J.binary(p,v);brier=(s-y)**2
 bins=[]
 for i in range(10):
  sel=(np.minimum((s*10).astype(int),9)==i)
  if sel.any():bins.append(dict(bin=i,n=int(sel.sum()),expected=float(s[sel].mean()),observed=float(y[sel].mean())))
 err=abs(float(nll.mean())-math.fsum(-math.log(float(a)) if b else -math.log1p(-float(a)) for a,b in zip(p.ravel(),v.ravel()))/v.size)
 req(err<1e-10,'scalar nll')
 perm=np.random.default_rng(15).permutation(v.size);ap2,auc2,_=ap_auc(s.ravel()[perm],y.ravel()[perm]);req(max(abs(ap-ap2),abs(auc-auc2))<1e-10,'tie invariance')
 return dict(ap=ap,roc_auc=auc,top10_capture=capture,response_nll=float(nll.mean()),response_brier=float(brier.mean()),timeout_ece=J.ece(s.ravel(),y.ravel()),expected_timeouts=float(s.sum()),observed_timeouts=int(y.sum()),bins=bins,scalar_error=err),nll,brier
def main():
 start=time.monotonic();w=json.loads((P/'weights.json').read_text());rec=json.loads((P/'receipt.json').read_text())
 req(J.sha(P/'response_gru.safetensors')==w['gru_sha'],'response weight')
 req(J.sha(P/'protocol.md')==w['protocol_sha'],'protocol')
 prev=json.loads((J.P/'training.json').read_text());req(J.sha(J.P/'mask_gap_gru.safetensors')==prev['weights_sha'],'choice weight')
 old=E.Net();old.load_weights(str(J.P/'mask_gap_gru.safetensors'))
 y,r,v,sg,_=E.target();q=E.evaluate(y,r,v,old)['mask_gap_gru'];x,b=J.response_features(v,r,q,w['p0'])
 dev=np.flatnonzero(sg!=4);test=np.flatnonzero(sg==4);rank=sorted(dev,key=lambda i:hashlib.sha256(f'joint1515:{i}'.encode()).hexdigest());va=np.array(rank[:len(rank)//5]);tr=np.array(rank[len(rank)//5:])
 req(hashlib.sha256(json.dumps([tr.tolist(),va.tolist(),test.tolist()]).encode()).hexdigest()==w['split_sha'],'split')
 m=J.Net();m.load_weights(str(P/'response_gru.safetensors'));xx=np.concatenate([np.ones((*x.shape[:2],1)),x],-1)
 pm,prior=markov(v,tr,w['p0'])
 pred={'constant':np.full_like(b,w['p0']),'beta':b,'logistic':J.sig(J.logit(b)+xx@np.array(w['logistic'])),'gru':J.gp(m,x,b),'response_markov':pm}
 out={};ls={};bs={}
 for label,idx in [('validation',va),('held_schedule',test)]:
  out[label]={}
  for k,p in pred.items():
   pp=p[idx,20:];vv=v[idx,20:];res,l,bb=metric(pp,vv);joint,_=J.score(pp,J.temp(q[idx],w['temperature']),y[idx,20:],vv);res['joint_nll']=joint['joint_nll'];out[label][k]=res
   if label=='held_schedule':ls[k]=l;bs[k]=bb
 req(abs(out['held_schedule']['gru']['joint_nll']-rec['scores']['selected_calibrated']['joint_nll'])<1e-8,'previous joint replay')
 # prefix mutation for new comparator: population remains train-only fixed by changing held-out rows
 v2=v.copy();v2[test,45:]=~v2[test,45:];pm2,_=markov(v2,tr,w['p0']);prefix=float(np.max(abs(pm[test,:46]-pm2[test,:46])));req(prefix==0,'prefix')
 ix=np.random.default_rng(1515).integers(len(test),size=(2000,len(test)));contrasts={}
 for k in ('constant','beta','logistic','response_markov'):
  contrasts[k]={}
  for key,arr in [('response_nll',ls),('response_brier',bs)]:
   d=(arr['gru']-arr[k]).mean(1);contrasts[k][key]=[float(d.mean()),*np.quantile(d[ix].mean(1),[.025,.975]).tolist()]
 # consecutive timeout on observed clock, not unobserved state
 vv=v[test,20:];prev=v[test,19:-1];rate=[float((~vv[prev==j]).mean()) for j in (False,True)]
 result=dict(status='PARTIAL_DEVELOPMENT_NO_PROMOTION',source_sha=J.sha(E.P/'external.csv'),response_sha=w['gru_sha'],choice_sha=json.loads((J.P/'training.json').read_text())['weights_sha'],split_sha=w['split_sha'],people=[len(tr),len(va),len(test)],trials=int(vv.size),timeout_prevalence=float((~vv).mean()),population_response_transition=prior,timeout_given_previous_timeout_or_response=rate,metrics=out,contrasts=contrasts,prefix_error=prefix,device=str(mx.default_device()),runtime_seconds=time.monotonic()-start,protocol_sha=J.sha(D/'protocol.md'),code_sha=J.sha(D/'rare.py'))
 (D/'receipt.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
 print(json.dumps({k:v for k,v in result.items() if k!='metrics'},indent=2));print(json.dumps({k:{j:{a:b for a,b in m.items() if a!='bins'} for j,m in v.items()} for k,v in out.items()},indent=2))
if __name__=='__main__':main()
