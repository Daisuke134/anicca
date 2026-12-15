import pathlib,json,hashlib,time,math
import numpy as np
import rollout_latent as R
from latent import fit,predict
D=pathlib.Path(__file__).resolve().parent
J,E,B=R.J,R.E,R.B
def req(x,msg):
 if not x:raise ValueError(msg)
def write(p,x):p.write_text(json.dumps(x,indent=2,sort_keys=True)+'\n')
def run():
 start=time.monotonic()
 w=json.loads((J.D/'weights.json').read_text()); prev=json.loads((J.P/'training.json').read_text())
 req(J.sha(J.D/'response_gru.safetensors')==w['gru_sha'] and J.sha(J.P/'mask_gap_gru.safetensors')==prev['weights_sha'],'checkpoint')
 req(J.sha(E.P/'external.csv')=='ad5acb1d3206d5302e2233f9d7aa3cb2eb1d7eb59fdc2c9090710944daec1f0d','source hash')
 y,r,v,sg,pay=R.source();dev=np.flatnonzero(sg!=4);rank=sorted(dev,key=lambda i:hashlib.sha256(f'joint1515:{i}'.encode()).hexdigest());va=np.array(rank[:len(rank)//5]);tr=np.array(rank[len(rank)//5:]);req(len(tr)==513 and len(va)==128 and not set(tr)&set(va),'split')
 _,p0=B.markov(v,tr,w['p0']);c=E.Net();c.load_weights(str(J.P/'mask_gap_gru.safetensors'));g=J.Net();g.load_weights(str(J.D/'response_gru.safetensors'));weights=(R.gru_weights(c),R.gru_weights(g),w,np.array(p0))
 models={};traces={}
 for name,d in [('hmm',1),('age3',3)]:
  fits=[fit(v[tr],d,i) for i in range(2)]
  m,curve=max(fits,key=lambda a:a[1][-1]);models[name]=m;traces[name]=[a[1] for a in fits]
  print('FIT',name,[a[1][-1] for a in fits],m,flush=True)
 write(D/'weights.json',dict(models=models,train_curves=traces,protocol_sha=J.sha(D/'protocol.md'),source_sha=J.sha(E.P/'external.csv'),base_response_sha=w['gru_sha'],base_choice_sha=prev['weights_sha']))
 saved=json.loads((D/'weights.json').read_text());req(saved['models']==models,'reload')
 modes={'beta':'response_beta','markov':'response_markov','logistic':'response_logistic','gru':'gru',**saved['models']}
 def evaluate(ids,mode,seed,teacher=False):
  yy=y[ids];rr=r[ids];vv=v[ids];n=len(ids)
  a=np.zeros((n,90),int);b=np.zeros((n,90));z=np.zeros((n,90),bool);p=np.zeros((n,70));q=np.zeros((n,70,4));u=np.random.default_rng(seed).random((n,70,2))
  for k in (2,3):
   ix=np.flatnonzero(sg[ids]==k)
   if not len(ix):continue
   out=R.rollout(yy[ix] if teacher else yy[ix,:20],rr[ix] if teacher else rr[ix,:20],vv[ix] if teacher else vv[ix,:20],pay[k],mode,weights,u[ix],teacher)
   for arr,val in zip((a,b,z,p,q),out):arr[ix]=val
   req(np.array_equal(a[ix,:20],yy[ix,:20]) and np.array_equal(z[ix,:20],vv[ix,:20]),'prefix')
   if not teacher:req(np.array_equal(b[ix,20:],np.where(z[ix,20:],pay[k][np.arange(20,90)[None,:],a[ix,20:]],0)),'reward')
  return a,b,z,p,q
 target=R.summaries(y[va],r[va],v[va]);res={};losses={};errors=[];means={}
 for name,mode in modes.items():
  _,_,_,p,q=evaluate(va,mode,0,True)
  if isinstance(mode,dict):
   err=float(np.max(abs(p-predict(v[va],mode)[:,20:])));errors.append(err);req(err<1e-12,'latent integration')
  met,loss,_=B.metric(p,v[va,20:]);joint,_=J.score(p,q,y[va,20:],v[va,20:]);losses[name]=loss.mean(1)
  rows=[];cts=[]
  for seed in range(1600,1608):
   a,b,z,_,_=evaluate(va,mode,seed);s=R.summaries(a,b,z);rows.append(R.dist(s,target));cts.append(s['timeout'])
  out={k:float(np.mean([row[k] for row in rows])) for k in rows[0] if k!='timeout_rate_by_horizon'};out['horizon']=np.mean([row['timeout_rate_by_horizon'] for row in rows],0).tolist()
  means[name]=np.mean(cts,0)
  res[name]=dict(response=met,joint_nll=joint['joint_nll'],rollout=out);print(name,met['response_nll'],met['ap'],out,flush=True)
 ix=np.random.default_rng(1608).integers(len(va),size=(2000,len(va)));ci={}
 for name in ['hmm','age3']:
  d=losses[name]-losses['gru'];ct=abs(means[name]-target['timeout'])-abs(means['gru']-target['timeout'])
  ci[name]={'nll_vs_gru':[float(d.mean()),*np.quantile(d[ix].mean(1),[.025,.975]).tolist()],'count_mae_vs_gru':[float(ct.mean()),*np.quantile(ct[ix].mean(1),[.025,.975]).tolist()]}
 # native teacher check, identical calibrated choice and frozen response
 sample=va[:16];qq=E.evaluate(y[sample],r[sample],v[sample],c)['mask_gap_gru'];x,b=J.response_features(v[sample],r[sample],qq,w['p0']);pp=J.gp(g,x,b)[:,20:];_,_,_,p,q=evaluate(sample,'gru',0,True)
 native=[float(abs(p-pp).max()),float(abs(q-J.temp(qq,w['temperature'])).max())];req(max(native)<2e-6,'native')
 aa=evaluate(sample,models['age3'],1600);bb=evaluate(sample,models['age3'],1600);req(all(np.array_equal(a,b) for a,b in zip(aa,bb)),'replay')
 receipt=dict(status='PARTIAL_DEVELOPMENT_NO_PROMOTION',train_people=len(tr),validation_people=len(va),validation_trials=len(va)*70,train_trials=len(tr)*90,em_updates=160,generated_trials=len(va)*70*len(modes)*8,actual=dict(timeout_mean=float(target['timeout'].mean()),horizon=target['by_horizon'].tolist(),reward_mean=float(target['reward'].mean())),results=res,ci=ci,latent_filter_error=max(errors),native_error=native,weights_sha=J.sha(D/'weights.json'),source_sha=saved['source_sha'],protocol_sha=saved['protocol_sha'],seconds=time.monotonic()-start)
 write(D/'receipt.json',receipt);print('COMPLETE',receipt['seconds'],flush=True)
if __name__=='__main__':run()
