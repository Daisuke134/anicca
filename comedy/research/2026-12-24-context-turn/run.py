"""Synthetic, context-conditioned turn release diagnostic. No human labels."""
import hashlib,json,time,sys
from pathlib import Path
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score,log_loss,brier_score_loss
from sklearn.preprocessing import StandardScaler
from scipy.special import expit
import sklearn, scipy
from prior_acoustic import synth,feats
ROOT=Path(__file__).resolve().parent
SEED=20261224
# Prefixes authored for this run; no previous test reused. Context is visible BEFORE prefix.
SETS={
 'train': ['The envelope is sealed','The battery is charged','The bread is warm','The doorbell is broken','The carpet is dry','The shelf is empty','The lamp is green','The soup is ready','The window is closed','The bell is loud','The map is folded','The table is clean'],
 'dev':['The kettle is full','The basket is heavy','The mirror is cracked','The curtain is open'],
 'test':['The locker is empty','The stamp is blue','The cushion is soft','The brush is clean','The coin is silver','The roof is dry','The gate is locked','The drawer is open','The plate is round','The badge is red','The pencil is sharp','The switch is off']}
VOICES={'train':['en-us','en-sc'],'dev':['en-uk-north'],'test':['en-uk-rp','en-uk-wmids']}
# Three cue families: familiar, paraphrase, ambiguous (identical visible input for both labels).
CUES={'train':[('Please give one detail.','Please give two details.'),('I only need one fact.','I need two facts.')],
 'dev':[('Give one detail please.','Give two details please.')],
 'test':[('Please give one detail.','Please give two details.'),('A single observation will do.','List a pair of observations.'),('Tell me about it.','Tell me about it.')]}
def sha(b):return hashlib.sha256(b).hexdigest()
def metric(y,p):return dict(n=len(y),auc=float(roc_auc_score(y,p)),nll=float(log_loss(y,p)),brier=float(brier_score_loss(y,p)),false_release=float(np.mean(p[y==0]>=.5)),miss=float(np.mean(p[y==1]<.5)))
def main():
 t=time.perf_counter(); prior=json.loads((ROOT/'prior_checkpoint.json').read_text()); rows=[]
 for split,ss in SETS.items():
  for i,s in enumerate(ss):
   for voice in VOICES[split]:
    a,_=synth(s,voice,160); f=feats(a); h=sha(a.astype('<f8').tobytes())
    for j,(release,hold) in enumerate(CUES[split]):
     for y,c in [(1,release),(0,hold)]:
      # deterministic exceptions: a speaker can stop early or add an unsolicited detail.
      label=1-y if split=='test' and j<2 and i in (2,8) else y
      rows.append(dict(split=split,scene=i,voice=voice,family=j,text=s,context=c,label=label,pcm_sha=h,features=f))
 tr=[r for r in rows if r['split']=='train']; X=np.array([r['features'] for r in tr]); Y=np.array([r['label'] for r in tr]); scaler=StandardScaler().fit(X)
 vec=TfidfVectorizer(ngram_range=(1,2),token_pattern=r'(?u)\b\w+\b').fit([r['context'] for r in tr]);
 def inputs(rs):
  a=scaler.transform(np.array([r['features'] for r in rs])); c=vec.transform([r['context'] for r in rs]).toarray(); return {'acoustic':a,'context':c,'fusion':np.column_stack([a,c])}
 models={};
 for k,x in inputs(tr).items():
  m=LogisticRegression(C=1,random_state=SEED,max_iter=1000).fit(x,Y); models[k]={'coef':m.coef_[0].tolist(),'intercept':float(m.intercept_[0])}
 ck={'seed':SEED,'C':1,'mean':scaler.mean_.tolist(),'scale':scaler.scale_.tolist(),'vocab':vec.vocabulary_,'idf':vec.idf_.tolist(),'models':models}
 path=ROOT/'checkpoint.json';path.write_text(json.dumps(ck,sort_keys=True,indent=2)+'\n');ck=json.loads(path.read_text());
 # Reload all parameters and vectorizer vocabulary / IDF for inference.
 sc=StandardScaler();sc.mean_=np.array(ck['mean']);sc.scale_=np.array(ck['scale']);sc.n_features_in_=24;scaler=sc
 v=TfidfVectorizer(ngram_range=(1,2),token_pattern=r'(?u)\b\w+\b',vocabulary=ck['vocab']);v.fit(['dummy']);v.idf_=np.array(ck['idf']);vec=v
 def predict(rs):
  a=np.array([r['features'] for r in rs]);p={'prior':np.full(len(rs),.5),'frozen_prior_acoustic':expit(((a-np.array(prior['mean']))/np.array(prior['scale']))@np.array(prior['coef'])+prior['intercept'])}
  for k,x in inputs(rs).items():p[k]=expit(x@np.array(ck['models'][k]['coef'])+ck['models'][k]['intercept'])
  return p
 out={}
 for split in SETS:
  rs=[r for r in rows if r['split']==split]; y=np.array([r['label'] for r in rs]);p=predict(rs);out[split]={k:metric(y,v) for k,v in p.items()}
  for i,r in enumerate(rs):r['predictions']={k:float(v[i]) for k,v in p.items()}
  if split=='test':
   for j,n in enumerate(['familiar','paraphrase','ambiguous']):
    mask=np.array([r['family']==j for r in rs]);out[n]={k:metric(y[mask],v[mask]) for k,v in p.items()}
   rng=np.random.default_rng(SEED); groups=np.array([r['scene'] for r in rs]);delta=[]
   for _ in range(2000):
    idx=np.concatenate([np.flatnonzero(groups==g) for g in rng.choice(np.unique(groups),len(np.unique(groups)),replace=True)]);delta.append(brier_score_loss(y[idx],p['fusion'][idx])-brier_score_loss(y[idx],p['acoustic'][idx]))
   out['fusion_minus_acoustic_brier_ci']=np.quantile(delta,[.025,.975]).tolist()
 data=ROOT/'predictions.json';data.write_text(json.dumps(rows,sort_keys=True,indent=2)+'\n');
 receipt=dict(status='synthetic development; no promotion',skill_sha='2241937f20c334db8f95f79a0e1c80dc5817742f',prior_checkpoint_sha=sha((ROOT/'prior_checkpoint.json').read_bytes()),checkpoint_sha=sha(path.read_bytes()),predictions_sha=sha(data.read_bytes()),source='original English fictional text; local eSpeak; no human data or third-party corpus',n=len(rows),unique_audio=len(set(r['pcm_sha'] for r in rows)),metrics=out,versions=dict(python=sys.version.split()[0],sklearn=sklearn.__version__,scipy=scipy.__version__),wall_seconds=time.perf_counter()-t,human='NOT_MEASURED',audience='NOT_MEASURED',llm_judge='NOT_RUN',cost='no additional paid compute',publish=False)
 (ROOT/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n'); print(json.dumps(receipt))
if __name__=='__main__':main()
