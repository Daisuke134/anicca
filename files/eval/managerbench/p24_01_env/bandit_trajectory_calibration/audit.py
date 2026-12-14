import json,pathlib,hashlib,math,collections
D=pathlib.Path(__file__).resolve().parent
def req(x,m):
 if not x:raise ValueError(m)
def log_receipt(n):
 s=(D/n).read_text();return json.loads(s[s.index('\n{')+1:])
a,b=log_receipt('run.log'),log_receipt('optimized.log')
(D/'receipt-normal.json').write_text(json.dumps(a,indent=2,sort_keys=True)+'\n')
for r in (a,b):r.pop('seconds')
req(a==b,'normal vs optimized')
# Independent selection and summary arithmetic using aggregate receipt, no access to test labels.
req(len(a['train_grid'])==18 and len({tuple(x['params']) for x in a['train_grid']})==18,'grid')
req(min(a['train_grid'],key=lambda x:(x['objective'],x['params']))['params']==a['selected']==[1.,0.,0.],'selection')
req(a['validation']['selected']==a['validation']['gru'],'no-op selected')
err=[]
for x in a['validation'].values():
 obj=x['transition_tv']+sum(abs(h-z) for h,z in zip(x['horizon'],a['actual']['horizon']))/3+x['reward_w1']/70
 err.append(abs(obj-x['objective']))
 # mean from weighted segment rates, 10/20/40 steps
 err.append(abs(sum(w*h for w,h in zip([10,20,40],x['horizon']))-x['timeout_mean']))
req(max(err)<1e-12,'objective or horizon counts')
req(a['train_generated']==513*70*18*2 and a['validation_generated']==128*70*5*12,'counts')
req(hashlib.sha256((D/'calibration.json').read_bytes()).hexdigest()==a['calibration_sha'],'calibration sha')
report=dict(normal_optimized_exact=True,grid_selection=True,selected_noop_exact=True,max_aggregate_error=max(err),counts=True,calibration_sha=True,scope='aggregate arithmetic only; not independent native predictor')
(D/'audit.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n');print(report)
