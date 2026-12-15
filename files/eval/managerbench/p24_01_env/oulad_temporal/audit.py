import csv,json,hashlib,pathlib,math,collections
import mlx.core as mx
from mlx_lm import load
from mlx_lm.tuner.utils import linear_to_lora_layers
D=pathlib.Path(__file__).resolve().parent
B=pathlib.Path.home()/"halo-training/hf-clean/hub/models--mlx-community--gemma-2-2b-it/snapshots/dc6514a8ea1e44d4d0add8090093b5e8857ea435"
def req(v,s):
 if not v:raise RuntimeError(s)
def read(n):return json.loads((D/n).read_text())
def digest(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(4194304),b''):h.update(b)
 return h.hexdigest()
def H(s):return hashlib.sha256(s.encode()).hexdigest()
def key(s):return H('oulad-v1:'+s)
def split(s):
 n=int(key(s),16)%10;return ('train' if n<6 else 'val' if n<8 else 'test')
r=read('receipt.json');p=read('private_eval.json');w=read('stat_weights.json');tlog=read('private_training.json');t=read('training.json')
req(all(digest(D/k)==v for k,v in r['source_hashes'].items()),'source')
req(digest(D/'new.safetensors')==r['new_adapter_sha']==t['weights_sha'],'adapter')
req(digest(D/'stat_weights.json')==r['stat_weights_sha'],'stat weights')
req(digest(D/'protocol.md')==r['protocol_sha'] and digest(D/'experiment.py')==r['script_sha'],'protocol')
plan={'train':[('BBB','2013B'),('DDD','2013B'),('FFF','2013B')],'val':[('EEE','2014B')],'test':[('AAA','2014J'),('CCC','2014J')]}
a=list(csv.DictReader(open(D/'assessments.csv')))
meta={g:sorted((int(v['date']),v['id_assessment'],float(v['weight'])) for v in a if (v['code_module'],v['code_presentation'])==g and v['assessment_type']=='TMA' and v['date'].isdigit())[:3] for v in plan.values() for g in v}
data=collections.defaultdict(dict)
for row in csv.DictReader(open(D/'studentAssessment.csv')):
 if row['is_banked']!='0' or not row['date_submitted'].lstrip('-').isdigit():continue
 j=row['id_assessment'];s=row['id_student'];day=int(row['date_submitted'])
 data[j][s]=min(day,data[j].get(s,day))
parts={}
for part,gs in plan.items():
 chosen={}
 for g in gs:
  a,b,c=meta[g]; cutoff=b[0]
  for pid in data[a[1]].keys()|data[b[1]].keys():
   if split(pid)!=part or pid in chosen:continue
   da,db,dc=[data[z[1]].get(pid,10**6) for z in [a,b,c]]
   if min(da,db)>cutoff or dc<=cutoff:continue
   states=[0 if day>cutoff else 1 if day<=meta0[0] else 2 for day,meta0 in [(da,a),(db,b)]]
   lead=[0 if day>cutoff else max(-2,min(2,(meta0[0]-day)/30)) for day,meta0 in [(da,a),(db,b)]]
   chosen[pid]={'pid':pid,'module':g[0],'term':g[1],'gap':c[0]-cutoff,'weight':c[2],'states':states,'lead':lead,'y':int(dc<=c[0])}
 parts[part]=sorted(chosen.values(),key=lambda z:key(z['pid']))
 req(len(parts[part])==r['splits'][part]['n'] and sum(z['y'] for z in parts[part])==r['splits'][part]['positives'],'split '+part)
ids=[{z['pid'] for z in parts[k]} for k in plan]
req(all(not ids[i]&ids[j] for i in range(3) for j in range(i+1,3)),'participant overlap')
train=parts['train'];te=parts['test'];ev=te[:32]
req([z['y'] for z in te]==p['full_y'] and [z['y'] for z in ev]==p['native_y'],'labels')
pop=(sum(z['y'] for z in train)+1)/(len(train)+2)
req(pop==w['population'],'pop')
table=collections.defaultdict(lambda:[0,0])
for z in train:
 k=','.join(map(str,z['states']));table[k][0]+=z['y'];table[k][1]+=1
req(dict(table)==w['stratified'],'hist table')
def score(ys,ps):
 req(len(ys)==len(ps) and all(0<=v<=1 and math.isfinite(v) for v in ps),'probability')
 n=len(ys)
 return {'nll':sum(-math.log(max(1e-7,min(1-1e-7,v if y else 1-v))) for y,v in zip(ys,ps))/n,'brier':sum((y-v)**2 for y,v in zip(ys,ps))/n,'accuracy':sum((v>=.5)==bool(y) for y,v in zip(ys,ps))/n}
errors=[];checks=0
for tag,ys,ps in [('full_test',p['full_y'],p['full_pred']),('native',p['native_y'],p['native_pred'])]:
 for name,v in ps.items():
  s=score(ys,v)
  for k,val in s.items():errors.append(abs(val-r[tag][name][k]));checks+=1
def logistic(z,history):
 x=[1,(z['gap']-45)/30,(z['weight']-15)/20]
 if history:x += [int(v==1) for v in z['states']]+[int(v==2) for v in z['states']]+z['lead']
 a=sum(i*j for i,j in zip(x,w['w1' if history else 'w0']))
 return 1/(1+math.exp(-max(-40,min(40,a))))
staterr=[]
for i,z in enumerate(te):
 s=','.join(map(str,z['states']));v,n=table[s]
 pred={'uniform':.5,'population':pop,'personal':(sum(j==1 for j in z['states'])+4*pop)/6,'stratified':(v+20*pop)/(n+20),'logistic_none':logistic(z,False),'logistic_own':logistic(z,True)}
 for k,a in pred.items():staterr.append(abs(a-p['full_pred'][k][i]))
req(max(errors)<1e-10 and max(staterr)<1e-12,'scalar scores')
m,tok=load(str(B));m.freeze();linear_to_lora_layers(m,1,{'rank':2,'scale':4.,'dropout':0.,'keys':['self_attn.q_proj','self_attn.v_proj']})
m.load_weights(list(mx.load(str(D/'new.safetensors')).items()),strict=False);m.eval()
a=tok.encode('A',add_special_tokens=False);b=tok.encode('B',add_special_tokens=False);ix=mx.array([a[0],b[0]])
def toks(z,flip):
 msg=f"A distance-learning student has a third tutor-marked assignment due in {z['gap']} days, worth {z['weight']:g}% of the course grade. At this point they have not yet submitted it."
 for j,s in enumerate(z['states']):
  desc=['not submitted as of now','submitted on or before its deadline','submitted after its deadline'][s]
  msg+=f" Assignment {j+1}: {desc}."
 msg+=" Predict whether they will submit the third assignment by its deadline. A: "+('No' if flip else 'Yes')+". B: "+('Yes' if flip else 'No')+". Reply only A or B."
 return tok.apply_chat_template([{'role':'user','content':msg}],add_generation_prompt=True,return_dict=False)
chain='0'*64
req(len(tlog)==24,'training events')
for i,(z,e) in enumerate(zip(train[:24],tlog)):
 req(z['pid']==e['pid'] and z['module']==e['module'] and z['term']==e['term'] and e['step']==i//2+1 and z['y']==e['semantic_target'],'training binding')
 req(H(json.dumps([toks(z,False),toks(z,True)],separators=(',',':')))==e['token_hash'],'token binding')
 payload={k:v for k,v in e.items() if k!='chain'}
 chain=H(json.dumps([chain,payload],sort_keys=True));req(chain==e['chain'],'chain')
req(chain==t['chain'],'final chain')
re=[]
for i,z in enumerate(ev):
 for f in (False,True):
  zz=m(mx.array([toks(z,f)]))[0,-1,:].astype(mx.float32);v=float(mx.softmax(zz[ix])[0].item());v=1-v if f else v
  re.append(abs(v-p['raw']['new_own'][i][int(f)]))
req(max(re)<1e-5,'native replay')
out={'status':'PASS','reconstructed_test_labels':len(te),'reconstructed_train_rows':len(train),'reconstructed_validation_rows':len(parts['val']),'participant_intersections':0,'scalar_metrics':checks,'max_metric_error':max(errors),'stat_predictions_checked':len(staterr),'max_stat_error':max(staterr),'training_events_verified':len(tlog),'native_replay_forwards':len(re),'max_native_error':max(re),'limitations':'Independent CSV grouping and scalar arithmetic; native replay shares MLX/tokenizer and prompt semantics; no optimizer replay or historical lineage proof.'}
(D/'audit.json').write_text(json.dumps(out,indent=2)+'\n');print(out,flush=True)
