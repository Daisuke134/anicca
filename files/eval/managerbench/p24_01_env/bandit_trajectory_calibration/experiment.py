import pathlib,json,hashlib,time,itertools
import numpy as np
import rollout_candidate as R
D=pathlib.Path(__file__).resolve().parent
J,E,B=R.J,R.E,R.B
def write(p,x):p.write_text(json.dumps(x,indent=2,sort_keys=True)+'\n')
def req(b,msg):
 if not b:raise ValueError(msg)
def metrics(z,actual):return R.dist(z,actual)
def aggregate(y,r,v,sg,pay,ids,mode,w,seed,teacher=False):
 yy=y[ids];rr=r[ids];vv=v[ids];n=len(ids)
 a=np.zeros((n,90),int);b=np.zeros((n,90));z=np.zeros((n,90),bool);p=np.zeros((n,70));q=np.zeros((n,70,4))
 u=np.random.default_rng(seed).random((n,70,2))
 for k in (2,3):
  ix=np.flatnonzero(sg[ids]==k)
  if not len(ix):continue
  g=R.rollout(yy[ix] if teacher else yy[ix,:20],rr[ix] if teacher else rr[ix,:20],vv[ix] if teacher else vv[ix,:20],pay[k],mode,w,u[ix],teacher)
  for arr,val in zip((a,b,z,p,q),g):arr[ix]=val
  req(np.array_equal(a[ix,:20],yy[ix,:20]),'prefix')
  if not teacher:req(np.array_equal(b[ix,20:],np.where(z[ix,20:],pay[k][np.arange(20,90)[None,:],a[ix,20:]],0)),'reward')
 return a,b,z,p,q
def run():
 start=time.monotonic();w=json.loads((J.D/'weights.json').read_text());prev=json.loads((J.P/'training.json').read_text())
 req(J.sha(J.D/'response_gru.safetensors')==w['gru_sha'] and J.sha(J.P/'mask_gap_gru.safetensors')==prev['weights_sha'],'checkpoint')
 y,r,v,sg,pay=R.source();dev=np.flatnonzero(sg!=4)
 rank=sorted(dev,key=lambda i:hashlib.sha256(f'joint1515:{i}'.encode()).hexdigest());va=np.array(rank[:len(rank)//5]);tr=np.array(rank[len(rank)//5:])
 req(len(tr)==513 and len(va)==128 and not set(tr)&set(va) and set(sg[tr])=={2,3} and set(sg[va])=={2,3},'split')
 _,p0=B.markov(v,tr,w['p0'])
 c=E.Net();c.load_weights(str(J.P/'mask_gap_gru.safetensors'));g=J.Net();g.load_weights(str(J.D/'response_gru.safetensors'))
 weights=(R.gru_weights(c),R.gru_weights(g),w,np.array(p0))
 data=(y,r,v,sg,pay)
 actual=R.summaries(y[tr],r[tr],v[tr])
 def evaluate(ids,mode,seeds):
  target=R.summaries(y[ids],r[ids],v[ids]);rows=[];counts=[];rewards=[]
  for seed in seeds:
   a,b,z,_,_=aggregate(*data,ids,mode,weights,seed)
   ss=R.summaries(a,b,z);rows.append(metrics(ss,target));counts.append(ss['timeout']);rewards.append(ss['reward'])
  out={k:float(np.mean([row[k] for row in rows])) for k in rows[0] if k!='timeout_rate_by_horizon'}
  out['horizon']=np.mean([row['timeout_rate_by_horizon'] for row in rows],0).tolist()
  out['objective']=out['transition_tv']+float(np.mean(abs(np.array(out['horizon'])-target['by_horizon'])))+out['reward_w1']/70
  return out,np.mean(counts,0),np.mean(rewards,0)
 # objective uses average horizon rates; fixed protocol.
 grid=[]
 for mode in itertools.product([0.,.5,1.],[-.4,0.,.4],[0.,.6]):
  out,_,_=evaluate(tr,mode,[1520,1521]);grid.append(dict(params=mode,**out));print(mode,out['objective'],flush=True)
 best=min(grid,key=lambda row:(row['objective'],row['params']));chosen=tuple(best['params'])
 params=dict(params=chosen,training_objective=best['objective'],response_sha=w['gru_sha'],choice_sha=prev['weights_sha'],protocol_sha=J.sha(D/'protocol.md'),source_sha=J.sha(E.M.P/'external.csv') if False else J.sha(E.P/'external.csv'),base_rollout_sha=J.sha(D.parent/'bandit-open-loop-20261215'/'rollout.py'))
 write(D/'calibration.json',params);req(json.loads((D/'calibration.json').read_text())==json.loads(json.dumps(params)),'reload')
 result={};means={};target=R.summaries(y[va],r[va],v[va])
 for name,mode in [('markov','markov'),('pvl','pvl'),('linear','linear'),('gru','gru'),('selected',chosen)]:
  out,ct,rew=evaluate(va,mode,range(1522,1534));means[name]=(ct,rew)
  _,_,_,p,q=aggregate(*data,va,mode,weights,0,teacher=True)
  vv=v[va,20:];yy=y[va,20:];nll=-(vv*np.log(np.clip(p,1e-12,1))+(~vv)*np.log(np.clip(1-p,1e-12,1))) - vv*np.log(np.take_along_axis(q,yy[...,None],axis=-1)[...,0])
  out['teacher_joint_nll']=float(nll.mean());result[name]=out;print(name,out,flush=True)
 ix=np.random.default_rng(1534).integers(len(va),size=(2000,len(va)));ci={}
 for name in ['linear','gru']:
  ci[name]={}
  for j,key in enumerate(['timeout','reward']):
   dif=abs(means['selected'][j]-target[key])-abs(means[name][j]-target[key]);ci[name][key]=[float(dif.mean()),*np.quantile(dif[ix].mean(1),[.025,.975]).tolist()]
 # explicit deterministic replay, no future values passed to generator, compare native teacher on 16 source participants
 sample=va[:16];qq=E.evaluate(y[sample],r[sample],v[sample],c)['mask_gap_gru'];x,b=J.response_features(v[sample],r[sample],qq,w['p0']);pp=J.gp(g,x,b)[:,20:];_,_,_,p,q=aggregate(*data,sample,'gru',weights,0,teacher=True)
 err=[float(abs(p-pp).max()),float(abs(q-J.temp(qq,w['temperature'])).max())];req(max(err)<2e-6,'native replay')
 out1=aggregate(*data,sample,chosen,weights,1522);out2=aggregate(*data,sample,chosen,weights,1522);req(all(np.array_equal(a,b) for a,b in zip(out1,out2)),'determinism')
 receipt=dict(status='PARTIAL_DEVELOPMENT_NO_PROMOTION',train_people=len(tr),validation_people=len(va),train_grid=grid,selected=chosen,validation=result,actual=dict(timeout_mean=float(target['timeout'].mean()),reward_mean=float(target['reward'].mean()),horizon=target['by_horizon'].tolist()),ci=ci,native_error=err,train_generated=len(tr)*70*18*2,validation_generated=len(va)*70*5*12,calibration_sha=J.sha(D/'calibration.json'),code_sha=J.sha(D/'experiment.py'),candidate_sha=J.sha(D/'rollout_candidate.py'),seconds=time.monotonic()-start)
 write(D/'receipt.json',receipt);print(json.dumps(receipt,indent=2),flush=True)
if __name__=='__main__':run()
