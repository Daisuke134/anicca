import csv,gzip,hashlib,datetime,collections,json,pathlib,math,re,platform
import numpy as np
P=pathlib.Path
def require(ok,msg):
 if not ok: raise ValueError(msg)
def split(i,salt):
 return int(hashlib.sha256((salt+i).encode()).hexdigest(),16)<7*2**256//10
def load(file,blob):
 raw=P(file).read_bytes()
 require(hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()==blob,'blob mismatch')
 vals=collections.defaultdict(list); dates=collections.defaultdict(set); stat=collections.Counter()
 with gzip.open(file,'rt') as f:
  for r in csv.DictReader(f):
   i=r['worker_id']
   if not split(i,'sro-retest-v1:'):continue
   if r['exp_stage']!='test':continue
   stat['test_rows']+=1
   dates[i].add(datetime.date.fromisoformat(r['finishtime'][:10]))
   require(r['condition'] in ('congruent','incongruent'),'condition')
   require((r['stim_word'].lower()==r['stim_color'].lower())==(r['condition']=='congruent'),'condition mismatch')
   require(int(float(r['key_press'])==float(r['correct_response']))==float(r['correct']),'key label mismatch')
   stat['key_audit']+=1
   rt=float(r['rt'])/1000
   if float(r['correct'])==1 and math.isfinite(rt) and rt>0:vals[i].append(math.log(rt))
 require(all(len(s)==1 for s in dates.values()),'ambiguous date')
 return vals,{i:next(iter(s)) for i,s in dates.items()},dict(stat),hashlib.sha256(raw).hexdigest()
def fit(z,y):
 X=np.column_stack([np.ones(len(z)),z]); a,b=np.linalg.lstsq(X,y,rcond=None)[0]
 v=float(np.mean((y-a-b*z)**2));return dict(a=float(a),b=float(b),v=v)
def main():
 a,ad,sa,ha=load('Complete.gz','366548861cc37115ce91b4438d810a92af0b91ab')
 b,bd,sb,hb=load('Retest.gz','8cd3d6a50c62f0a701bc5211a97727354384ee64')
 official=set(re.findall(r"'s\d{3}'",P('times.R').read_text()))
 ids=sorted(i for i in a.keys()&b.keys() if min(len(a[i]),len(b[i]))>=20)
 require(all(i in ad and i in bd for i in ids),'missing date')
 require(all((bd[i]-ad[i]).days>0 for i in ids),'nonpositive delay')
 tr=[i for i in ids if split(i,'sro-timeaware-v1:')]; te=sorted(set(ids)-set(tr))
 require(len(tr)>2 and len(te)>2 and not set(tr)&set(te),'split')
 def arr(ids):
  return tuple(np.array(v) for v in ([np.mean(a[i]) for i in ids],[np.mean(b[i]) for i in ids],[(bd[i]-ad[i]).days for i in ids]))
 x,y,d=arr(tr); X,Y,D=arr(te); center=float(x.mean()); z=x-center
 pa=fit(z,y); t=fit(d-110,y)
 candidates=[(fit(z*np.exp(-lam*(d-110)),y),float(lam)) for lam in np.linspace(0,.03,61)]
 require(abs(candidates[0][0]['v']-pa['v'])<1e-12,'nested affine')
 best,lam=min(candidates,key=lambda q:q[0]['v'])
 shift=float(np.mean(y-x))
 params={'center':center,'population':{'a':float(y.mean()),'v':float(y.var())},'direct':{'v':float(np.mean((y-x)**2))},'shift':{'a':shift,'v':float(np.mean((y-x-shift)**2))},'affine':pa,'time_only':t,'timeaware':{**best,'lambda':lam}}
 p=P('params.json');p.write_text(json.dumps(params,sort_keys=True,indent=2)+'\n')
 par=json.loads(p.read_text());require(par==params,'reload')
 def pred(k,x,d):
  q=par[k]; a=q.get('a',0); b=q.get('b',0)
  if k=='population': m=np.full(len(x),a)
  elif k=='direct':m=x
  elif k=='shift':m=x+a
  elif k=='affine':m=a+b*(x-par['center'])
  elif k=='time_only':m=a+b*(d-110)
  elif k=='timeaware':m=a+b*(x-par['center'])*np.exp(-q['lambda']*(d-110))
  else:raise ValueError(k)
  return m,q['v']
 preds={k:pred(k,X,D) for k in ('population','direct','shift','affine','time_only','timeaware')}
 preds['wrong_timeaware']=pred('timeaware',np.roll(X,1),D)
 metrics={};loss={}
 for k,(m,v) in preds.items():
  require(v>0 and np.isfinite(m).all(),'finite predictions')
  l=.5*(np.log(2*np.pi*v)+(Y-m)**2/v);loss[k]=l
  independently=np.array([.5*math.log(2*math.pi*v)+(float(yy)-float(mm))**2/(2*v) for yy,mm in zip(Y,m)])
  require(np.max(abs(independently-l))<1e-12,'scalar check')
  metrics[k]={'nll':float(l.mean()),'mae':float(abs(Y-m).mean()),'coverage90':float((abs(Y-m)<=1.6448536269514722*math.sqrt(v)).mean())}
 rng=np.random.default_rng(20261216); idx=rng.integers(0,len(te),(4000,len(te)))
 contrasts={}
 for k in preds:
  if k=='timeaware':continue
  dif=loss['timeaware']-loss[k]
  contrasts[k]={'delta_nll':float(dif.mean()),'ci95':np.quantile(dif[idx].mean(axis=1),[.025,.975]).tolist()}
 receipt={'status':'PARTIAL_DEVELOPMENT_ONLY','source_commit':'4e6e837fb5aaca87ed5914fd9be251156f43eec9','source_sha256':[ha,hb],'author_analysis_commit':'0ebeeb018a001e69adbaa895cac5c7a042fef2d3','author_worker_list_n':len(official),'eligible_in_author_list':sum(i in official for i in ids),'official_qc_verified':False,'prior_train_eligible':len(ids),'fit_people':len(tr),'development_people':len(te),'previous_test_scored':0,'train_date_summary':[int(d.min()),float(d.mean()),int(d.max()),len(set(d))],'dev_date_summary':[int(D.min()),float(D.mean()),int(D.max()),len(set(D))],'audit':[sa,sb],'metrics':metrics,'contrasts':contrasts,'params':params,'params_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'native_manager':False,'numpy':np.__version__,'python':platform.python_version(),'independent_scalar_verified':True}
 P('receipt.json').write_text(json.dumps(receipt,sort_keys=True,indent=2)+'\n'); print(json.dumps(receipt,indent=2))
if __name__=='__main__':main()
