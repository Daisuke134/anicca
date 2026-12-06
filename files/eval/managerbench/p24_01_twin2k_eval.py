"""P24.01: offline aggregate held-person pricing diagnostic; no personal rows exported."""
import json,hashlib,platform,sys
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.preprocessing import OneHotEncoder
from sklearn.linear_model import LogisticRegression
from sklearn.neighbors import NearestNeighbors
from sklearn.metrics import roc_auc_score
from scipy.special import expit,logit
def require(x,msg):
    if not x: raise ValueError(msg)
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(f):
    d=pd.read_csv(f,skiprows=[1]); d['TWIN_ID']=pd.to_numeric(d['TWIN_ID'],errors='raise').astype(int)
    require(d.TWIN_ID.is_unique,'id uniqueness');return d.set_index('TWIN_ID').sort_index()
files={'truth':'responses_wave1_3_formatted.csv','retest':'responses_wave4_formatted.csv','gpt_full':'text.csv','gpt_demo':'demo.csv','gemini_full':'gemini.csv'}
d={k:load(v) for k,v in files.items()}
ids=d['truth'].index
require(len(ids)==2058 and all(x.index.equals(ids) for x in d.values()),'id alignment')
cols=[f'{i}_Q295' for i in range(1,41)]
def binary(x):
    z=x[cols].apply(pd.to_numeric,errors='coerce').to_numpy(float)
    require(np.isin(z,[1,2]).all(),'invalid pricing answer')
    return (z==1).astype(float)
ys={k:binary(v) for k,v in d.items()}
y=ys['truth']
hist=pd.read_csv('history.csv').set_index('pid').sort_index()
require(hist.index.equals(ids),'history alignment')
# Only non-target, non-sensitive experimental choice features (not demographics or health).
features=['QID224','QID226','QID227','QID228','QID229','QID230','QID149','QID150','QID151','QID152','QID117','QID119','QID120','QID121','QID122','QID231']
catalog=json.load(open('catalog.json')); meta={q['QuestionID']:q for q in catalog}
require(all(meta[k]['source']=='wave1_3_persona_json' for k in features),'history source')
X=hist[features].fillna('MISSING').astype(str)
rng=np.random.default_rng(1092)
ix=rng.permutation(len(ids)); train,test=ix[:1646],ix[1646:]
require(len(set(train)&set(test))==0,'split overlap')
enc=OneHotEncoder(handle_unknown='ignore',sparse_output=False)
xt=enc.fit_transform(X.iloc[train]); xe=enc.transform(X.iloc[test])
# Strict protocol: no own target responses supplied, but labels for other people allowed.
# Population: item frequency on other people; personal empirical prior: kNN of pre-holdout history.
prior=(y[train].sum(axis=0)+1)/(len(train)+2)
pop=np.broadcast_to(prior,(len(test),40))
nn=NearestNeighbors(n_neighbors=50,metric='euclidean').fit(xt)
def predict_near(z):
    idx=nn.kneighbors(z,return_distance=False)
    return (y[train][idx].sum(axis=1)+1)/52
near=predict_near(xe)
permutation=np.roll(np.arange(len(test)),1)
donor=predict_near(xe[permutation])
lr=np.column_stack([LogisticRegression(C=1,max_iter=500,random_state=1092).fit(xt,y[train,j]).predict_proba(xe)[:,1] for j in range(40)])
def score(p,t):
    require(p.shape==t.shape and np.isfinite(p).all() and ((p>0)&(p<1)).all(),'probabilities')
    loss=-(t*np.log(p)+(1-t)*np.log1p(-p))
    b=(p-t)**2
    bidx=np.minimum((p*10).astype(int),9)
    bins=[dict(n=int((bidx==i).sum()),pred=float(p[bidx==i].mean()),actual=float(t[bidx==i].mean())) for i in range(10) if (bidx==i).any()]
    return dict(n=int(t.size),accuracy=float(((p>=.5)==t).mean()),nll=float(loss.mean()),brier=float(b.mean()),auc=float(roc_auc_score(t.ravel(),p.ravel())),ece10=float(sum(z['n']*abs(z['pred']-z['actual']) for z in bins)/t.size),bins=bins),loss
def hard(z,t): return dict(n=int(t.size),accuracy=float((z==t).mean()),yes_rate=float(z.mean()))
strict={}; losses={}
for k,p in [('population_prior',pop),('personal_neighbor_prior',near),('wrong_person_neighbor_prior',donor),('personal_logistic',lr)]:
    strict[k],losses[k]=score(p,y[test])
for k in ['retest','gpt_full','gpt_demo','gemini_full']:strict[k]=hard(ys[k][test],y[test])
strict['human_normalized_gpt']=strict['gpt_full']['accuracy']/strict['retest']['accuracy']
def pair_ci(delta):
    z=delta.mean(axis=1); r=np.random.default_rng(1092)
    a=z[r.integers(0,len(z),size=(2000,len(z)))].mean(axis=1)
    return [float(z.mean()),*map(float,np.quantile(a,[.025,.975]))]
contrast={'personal_vs_population_nll':pair_ci(losses['personal_neighbor_prior']-losses['population_prior']),'own_vs_wrong_nll':pair_ci(losses['personal_neighbor_prior']-losses['wrong_person_neighbor_prior']),'logistic_vs_population_nll':pair_ci(losses['personal_logistic']-losses['population_prior'])}
# Separate adaptation: first 20 pricing responses become support, final 20 remain targets.
# This is NOT official 88-question OOD protocol. Fixed shrinkage personal intercept.
s=np.arange(20); q=np.arange(20,40)
shift=(y[test][:,s]-prior[s]).mean(axis=1)*3
own=expit(logit(prior[q])[None,:]+shift[:,None]); wrong=expit(logit(prior[q])[None,:]+shift[permutation,None])
p0=np.broadcast_to(prior[q],own.shape)
support={}
ls={}
for k,p in [('population_prior',p0),('personal_prior',own),('wrong_person_prior',wrong)]:
    support[k],ls[k]=score(p,y[test][:,q])
support_contrast={'own_vs_pop':pair_ci(ls['personal_prior']-ls['population_prior']),'own_vs_wrong':pair_ci(ls['personal_prior']-ls['wrong_person_prior'])}
res=dict(python=sys.version.split()[0],machine=platform.machine(),source_revision='f883165a3026fde855dfd448e0cd16443ab257b6',files_sha256={f:sha(f) for f in list(files.values())+['history.csv','catalog.json']},participants=len(ids),train=len(train),test=len(test),split_sha256=hashlib.sha256(ids.to_numpy()[test].astype('<i8').tobytes()).hexdigest(),features=features,strict=strict,strict_contrast=contrast,strict_personalization_lift=1-strict['personal_neighbor_prior']['nll']/strict['population_prior']['nll'],adapted_support=support,adapted_contrast=support_contrast,adapted_personalization_lift=1-support['personal_prior']['nll']/support['population_prior']['nll'],catalog_count=len(catalog),blocks={k:int(v) for k,v in pd.Series([x['BlockName'].strip() for x in catalog]).value_counts().items()})
Path('twin_receipt.json').write_text(json.dumps(res,indent=2,allow_nan=False)+'\n')
print(json.dumps({k:v for k,v in res.items() if k not in ('blocks','strict','adapted_support')},indent=2))
for key in ['strict','adapted_support']:
 print(key,{k:{i:j for i,j in v.items() if i!='bins'} if isinstance(v,dict) else v for k,v in res[key].items()})
