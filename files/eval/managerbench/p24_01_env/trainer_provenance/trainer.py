import csv, hashlib, json, pathlib, re, math, sys, time
import numpy as np
from collections import Counter
from lineage_gate import verify_manifest
D=pathlib.Path(__file__).parent
C=pathlib.Path.home()/'halo-training/research-cache/twin-ae844ad'
def req(x,m):
 if not x: raise ValueError(m)
def cj(x): return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def sha(x): return hashlib.sha256(x).hexdigest()
def hf(p): return sha(p.read_bytes())
def write(name,obj): (D/name).write_bytes(cj(obj)+b'\n')
def read(name): return json.loads((D/name).read_text())
expected={'wave1_3_response_label.csv':'4d735be9e5f00d072d17be25029cef524de9ec383911a4acc44f0b64a9c5818c','wave4_response_label.csv':'02eb7eeff000406ff70c954565dada7a4a8d997c2f8152aec8d32a1e719e3681','question_catalog.json':'e72e305f0c7c83bb990e97de4c0cf2c718ead18cc197239b7feeb354c9ac1bef'}
revision='ae844ad12168c18d604fad0f68e1de8041cc23bf'
req(hf(C/'wave1_3_response_label.csv')==expected['wave1_3_response_label.csv'] and hf(C/'question_catalog.json')==expected['question_catalog.json'],'input digest')
qs={q['QuestionID']:q for q in json.loads((C/'question_catalog.json').read_text()) if q['QuestionID'].startswith('QID9_') and int(q['QuestionID'].split('_')[1]) not in {2,12,18,31,36}}
order=sorted(qs,key=lambda k:sha(('latent-20261214:'+k).encode()))
support,tq,vq,eq=order[:12],order[12:24],order[24:29],order[29:]
req(len(set(order))==35,'questions')
def load(name):
 out={}
 with (C/name).open() as f:
  for row in csv.DictReader(f):
   k=row['pid'].strip().removeprefix('pid_')
   req(k not in out,'duplicate person')
   out[k]={q:row[q] for q in order}
 return out
h=load('wave1_3_response_label.csv')
pids=sorted(h,key=lambda k:sha(('twin-env-v1:42:'+k).encode()))
tr,va,te=pids[:1646],pids[1646:1852],pids[1852:]
splits={p:s for s,pp in zip(['train','validation','test'],[tr,va,te]) for p in pp}
split_sha=sha(cj(splits))
req(split_sha=='7415fcbcbcaa602c2e3ad47a5c1dc5350854ba35aa2b738470ecaa576eb5c769','split')
def val(row,q):
 v=row[q]; req(v in qs[q]['Options'],'binary');return int(v==qs[q]['Options'][0])
def metadata(q):
 price=float(re.search(r'priced at: \$([\d.]+)',qs[q]['QuestionText']).group(1).rstrip('.'))
 return [math.log1p(price),float(int(q.split('_')[1]) in {3,8,14,17,24,33,40})]
f=np.array([metadata(q) for q in tq]);center=f.mean(0);scale=np.maximum(f.std(0),.1)
def example(pid,q,labels):
 hist=[val(h[pid],j) for j in support]; m=sum(hist)/len(hist)
 a,b=(np.array(metadata(q))-center)/scale
 x=[1.,m,float(a),float(b),m*float(a),m*float(b)]
 return x,val(labels[pid],q),hist
keys=[(p,q) for p in tr for q in tq]
X=np.array([example(p,q,h)[0] for p,q in keys]);Y=np.array([example(p,q,h)[1] for p,q in keys])
# Only the actual batch passed to optimizer is logged; IDs remain local.
def batch_payload(ids):
 return [{'index':int(i),'pid':keys[i][0],'qid':keys[i][1],'x':X[i].tolist(),'y':int(Y[i]),'support':[val(h[keys[i][0]],q) for q in support]} for i in ids]
def sig(z): return 1/(1+np.exp(-np.clip(z,-35,35)))
rng=np.random.default_rng(20261214)
schedule=[rng.permutation(len(keys)).tolist() for _ in range(3)]
w=np.zeros(6); chain='0'*64; log=[]; counts=Counter(); expanded=[]
for epoch,seq in enumerate(schedule):
 for j in range(0,len(seq),128):
  ids=seq[j:j+128]; xb,yb=X[ids],Y[ids]
  payload=batch_payload(ids)
  req(all(splits[r['pid']]=='train' and r['qid'] in tq for r in payload),'unauthorized batch')
  g=xb.T@(sig(xb@w)-yb)/len(ids);g[1:]+=.01*w[1:];w-=.2*g
  for r in payload:
   counts[r['pid']]+=1
   for q in support+[r['qid']]:
    expanded.append({'row_index':len(expanded),'pid':r['pid'],'qid':q})
  event={'epoch':epoch,'step':len(log),'indices':ids,'payload_sha256':sha(cj(payload)),'previous':chain}
  chain=sha(cj(event));log.append({**event,'chain':chain})
write('batch_log.json',log)
write('weights.json',{'w':w.tolist(),'pop':float(Y.mean()),'center':center.tolist(),'scale':scale.tolist(),'support':support,'trainq':tq,'valq':vq,'testq':eq})
# Construct manifest from trainer-emitted events; prior gate verifies exact byte links.
files={'weights_sha256':D/'weights.json','train_file_sha256':C/'wave1_3_response_label.csv','training_code_sha256':D/'trainer.py'}
held=set(vq+eq)
manifest={**{k:hf(v) for k,v in files.items()},'participant_split_sha256':split_sha,'base_revision':None,'contributors_sha256':sha(cj(expanded)),'train_rows':len(expanded),'held_question_set_sha256':sha(cj(sorted(held))),'contributor_counts':{'train':len(expanded)},'batch_log_sha256':hf(D/'batch_log.json'),'chain':chain,'source_revision':revision,'source_hashes':expected,'protocol_sha256':hf(D/'protocol.md'),'model_type':'standalone logistic; no base LLM'}
write('manifest.json',manifest)
if manifest['base_revision'] is not None: raise ValueError('standalone model has no base LLM')
# The old LLM-specific gate requires a 40-hex base_revision. Use a compatibility
# projection ONLY to exercise its contributor/byte predicates, never claim base lineage.
req(verify_manifest({**manifest,'base_revision':revision},files,expanded,splits,split_sha,held),'prior gate compatibility projection')
# Independent verifier re-derives actual rows and replays optimizer with scalar summations.
def verify(log, man, checkpoint):
 req(man['batch_log_sha256']==sha(cj(log)+b'\n'),'log digest')
 req(man['weights_sha256']==sha(cj(checkpoint)+b'\n'),'checkpoint digest')
 req(man['participant_split_sha256']==split_sha and man['source_hashes']==expected,'source/split')
 ww=[0.]*6; prev='0'*64; seen=Counter(); n=0; byepoch=Counter()
 for step,event in enumerate(log):
  ids=event['indices']; ep=event['epoch']
  req(step==event['step'] and event['previous']==prev,'sequence')
  req(ep in range(3) and ids==schedule[ep][byepoch[ep]:byepoch[ep]+128],'schedule')
  req(all(type(i)==int and 0<=i<len(keys) for i in ids),'index')
  records=[]
  for idx in ids:
   pid,q=keys[idx];req(splits[pid]=='train' and q in tq and not (set(support) & held),'authorized')
   x,y,history=example(pid,q,h)
   records.append({'index':idx,'pid':pid,'qid':q,'x':x,'y':y,'support':history})
   seen[pid]+=1
  req(sha(cj(records))==event['payload_sha256'],'consumed bytes')
  evt={k:v for k,v in event.items() if k!='chain'}
  prev=sha(cj(evt));req(prev==event['chain'],'chain')
  residual=[]
  for row in records:
   z=math.fsum(a*b for a,b in zip(row['x'],ww))
   residual.append(1/(1+math.exp(-max(-35,min(35,z))))-row['y'])
  gg=[math.fsum(r['x'][k]*e for r,e in zip(records,residual))/len(ids)+(.01*ww[k] if k else 0) for k in range(6)]
  ww=[a-.2*b for a,b in zip(ww,gg)]
  byepoch[ep]+=len(ids);n+=len(ids)
 req(prev==man['chain'] and n==3*len(keys) and len(seen)==len(tr) and all(v==3*len(tq) for v in seen.values()),'coverage')
 delta=max(abs(a-b) for a,b in zip(ww,checkpoint['w']));req(delta<1e-12,'optimizer replay')
 return delta
ck=read('weights.json');m=read('manifest.json');events=read('batch_log.json')
delta=verify(events,m,ck)
# tamper cases, some recompute outer digest so inner validation is tested
def rejected(fn):
 try: fn()
 except (ValueError,KeyError,IndexError,TypeError): return True
 return False
def attack(kind):
 l=[dict(e) for e in events]; mm=dict(m); c=dict(ck)
 if kind=='missing_batch':l.pop()
 if kind=='altered_payload':l[0]['payload_sha256']='1'*64
 if kind=='wrong_index':l[0]['indices']=[len(keys)]+l[0]['indices'][1:]
 if kind=='changed_weight':c['w']=[ck['w'][0]+.1]+ck['w'][1:];mm['weights_sha256']=sha(cj(c)+b'\n')
 if kind=='wrong_source':mm['source_hashes']={}
 if kind=='bad_outer':mm['batch_log_sha256']='0'*64
 else:mm['batch_log_sha256']=sha(cj(l)+b'\n')
 return verify(l,mm,c)
tests={k:rejected(lambda k=k:attack(k)) for k in ['missing_batch','altered_payload','wrong_index','changed_weight','wrong_source','bad_outer']}
req(all(tests.values()),'tamper')
# Evaluation data only opened after checkpoint frozen and audit.
req(hf(C/'wave4_response_label.csv')==expected['wave4_response_label.csv'],'wave4 digest')
y4=load('wave4_response_label.csv');req(set(h)==set(y4),'join')
def evaluate(ids,items):
 xx=[];yy=[];pp=[]
 for p in ids:
  for q in items:
   x,y,hs=example(p,q,y4);xx.append(x);yy.append(y);pp.append((sum(hs)+4*ck['pop'])/16)
 y=np.array(yy); predictions={'uniform':np.full(len(y),.5),'population':np.full(len(y),ck['pop']),'personal':np.array(pp),'audited_logistic':sig(np.array(xx)@np.array(ck['w']))}
 def loss(p):return -y*np.log(np.clip(p,1e-12,1-1e-12))-(1-y)*np.log1p(-np.clip(p,1e-12,1-1e-12))
 def score(p):
  ece=0
  for j in range(10):
   z=np.minimum((p*10).astype(int),9)==j
   if z.any():ece+=z.mean()*abs(p[z].mean()-y[z].mean())
  return {'nll':float(loss(p).mean()),'brier':float(((p-y)**2).mean()),'ece10':float(ece),'accuracy':float(((p>=.5)==y).mean())}
 return {k:score(p) for k,p in predictions.items()},(loss(predictions['audited_logistic'])-loss(predictions['personal'])).reshape(len(ids),len(items))
v,_=evaluate(va,vq);selected=min(v,key=lambda k:v[k]['nll'])
t,d=evaluate(te,eq)
brng=np.random.default_rng(42);boot=[float(d[np.ix_(brng.integers(len(te),size=len(te)),brng.integers(len(eq),size=len(eq)))].mean()) for _ in range(2000)]
receipt={'status':'PARTIAL_DEVELOPMENT_ONLY_NO_PROMOTION','source_revision':revision,'source_hashes':expected,'participant_split_sha256':split_sha,'participants':[len(tr),len(va),len(te)],'question_counts':[len(support),len(tq),len(vq),len(eq)],'train_unique_examples':len(keys),'optimizer_updates':len(log),'consumed_example_occurrences':sum(counts.values()),'source_response_occurrences':len(expanded),'held_contributors':0,'held_questions':0,'distinct_train_contributors':len(counts),'batch_log_sha256':m['batch_log_sha256'],'chain':chain,'weights_sha256':m['weights_sha256'],'manifest_sha256':hf(D/'manifest.json'),'code_sha256':hf(D/'trainer.py'),'protocol_sha256':m['protocol_sha256'],'prior_gate_compatibility_projection_pass':True,'base_llm_revision':None,'independent_scalar_optimizer_max_error':delta,'tamper_tests':tests,'validation':v,'selected':selected,'test':t,'test_cases':len(te)*len(eq),'logistic_minus_personal':float(d.mean()),'crossed95':np.quantile(boot,[.025,.975]).tolist(),'numpy':np.__version__,'native_manager_forwards':0,'base_pretraining_unknown':True,'raw_logs_local_only':True}
write('receipt.json',receipt);print(json.dumps(receipt,indent=2))

