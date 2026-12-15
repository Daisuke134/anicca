import csv,gzip,hashlib,math,collections,json,pathlib,sys,platform
import numpy as np
def require(ok,msg):
 if not ok: raise ValueError(msg)
def load(path,blob):
 b=pathlib.Path(path).read_bytes()
 require(hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()==blob,'blob mismatch')
 stats=collections.Counter(); data=collections.defaultdict(list)
 with gzip.open(path,'rt') as f:
  for r in csv.DictReader(f):
   stats['all_rows']+=1
   if r['exp_stage']!='test':continue
   stats['test_rows']+=1
   require(r['condition'] in ('congruent','incongruent'),'condition')
   require((r['stim_word'].lower()==r['stim_color'].lower())==(r['condition']=='congruent'),'stimulus condition disagreement')
   if float(r['correct'])!=1: stats['not_correct']+=1;continue
   rt=float(r['rt'])/1000
   if not math.isfinite(rt) or rt<=0: stats['invalid_rt']+=1;continue
   data[r['worker_id']].append(math.log(rt));stats['valid_rt']+=1
 stats['people']=len(data)
 return data,dict(stats),hashlib.sha256(b).hexdigest()
def main():
 a,sa,ha=load('Complete.gz','366548861cc37115ce91b4438d810a92af0b91ab')
 b,sb,hb=load('Retest.gz','8cd3d6a50c62f0a701bc5211a97727354384ee64')
 common=sorted(set(a)&set(b))
 ids=[i for i in common if min(len(a[i]),len(b[i]))>=20]
 tr=[i for i in ids if int(hashlib.sha256(('sro-retest-v1:'+i).encode()).hexdigest(),16)<7*2**256//10]
 te=sorted(set(ids)-set(tr))
 require(not set(tr)&set(te) and len(tr)>2 and len(te)>2,'split')
 x=np.array([np.mean(a[i]) for i in tr]);y=np.array([np.mean(b[i]) for i in tr])
 X=np.array([np.mean(a[i]) for i in te]);Y=np.array([np.mean(b[i]) for i in te])
 beta=float(np.mean((x-x.mean())*(y-y.mean()))/np.var(x))
 alpha=float(y.mean()-beta*x.mean());shift=float(np.mean(y-x))
 params={'pop_mean':float(y.mean()),'pop_var':float(np.var(y)),'shift':shift,'shift_var':float(np.mean((y-x-shift)**2)),'alpha':alpha,'beta':beta,'affine_var':float(np.mean((y-alpha-beta*x)**2)),'direct_var':float(np.mean((y-x)**2))}
 p=pathlib.Path('params.json');p.write_text(json.dumps(params,sort_keys=True,indent=2)+'\n')
 par=json.loads(p.read_text());require(par==params,'reload')
 predictions={'population':(np.full(len(X),par['pop_mean']),par['pop_var']),'direct':(X,par['direct_var']),'shift':(X+par['shift'],par['shift_var']),'own_affine':(par['alpha']+par['beta']*X,par['affine_var']),'wrong_affine':(par['alpha']+par['beta']*np.roll(X,1),par['affine_var'])}
 metrics={};loss={}
 for k,(m,v) in predictions.items():
  require(v>0,'variance')
  l=.5*(np.log(2*np.pi*v)+(Y-m)**2/v);loss[k]=l
  independent=np.array([.5*math.log(2*math.pi*v)+(float(yy)-float(mm))**2/(2*v) for yy,mm in zip(Y,m)])
  require(np.max(abs(independent-l))<1e-12,'independent scalar')
  metrics[k]={'nll':float(l.mean()),'mae':float(abs(Y-m).mean()),'coverage90':float((abs(Y-m)<=1.6448536269514722*math.sqrt(v)).mean())}
 rng=np.random.default_rng(20261216);idx=rng.integers(0,len(te),(4000,len(te)))
 contrasts={}
 for k in ['population','direct','shift','wrong_affine']:
  d=loss['own_affine']-loss[k]
  contrasts[k]={'delta_nll':float(d.mean()),'ci95':np.quantile(d[idx].mean(axis=1),[.025,.975]).tolist()}
 receipt={'status':'PARTIAL_RESEARCH_ONLY_NEW_STUDY_HELD_PERSON','source_commit':'4e6e837fb5aaca87ed5914fd9be251156f43eec9','sha256':[ha,hb],'data':[sa,sb],'paired_people':len(common),'eligible_people':len(ids),'train_people':len(tr),'test_people':len(te),'train_valid_trials':[sum(len(a[i]) for i in tr),sum(len(b[i]) for i in tr)],'test_valid_trials':[sum(len(a[i]) for i in te),sum(len(b[i]) for i in te)],'params':params,'params_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'metrics':metrics,'contrasts':contrasts,'test_person_corr':float(np.corrcoef(X,Y)[0,1]),'split_disjoint':True,'scalar_nll_verified':True,'numpy':np.__version__,'python':platform.python_version(),'time_decay_fitted':False,'native_manager':False,'official_qc_cohort':False}
 pathlib.Path('receipt.json').write_text(json.dumps(receipt,indent=2,sort_keys=True)+'\n')
 print(json.dumps(receipt,indent=2))
if __name__=='__main__':main()
