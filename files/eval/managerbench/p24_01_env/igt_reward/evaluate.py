from reward import *
def external():
 m=json.loads((D/'external-manifest.json').read_text());ys=[];rs=[];names=[]
 if len(m)!=59 or len({x['folder'] for x in m})!=59:raise ValueError('manifest')
 for f in sorted(m,key=lambda x:x['folder']):
  p=D/'external'/(f['folder']+'.csv')
  if sha(p)!=f['sha256']:raise ValueError('external hash')
  x=list(csv.DictReader(p.open()))[:90]
  if [int(row['iteration']) for row in x]!=list(range(1,91)):raise ValueError('iteration')
  y=np.array(['ABCD'.index(row['decision']) for row in x]);g=np.array([float(row['win']) for row in x]);l=np.array([float(row['lose']) for row in x])
  if np.any(g<0) or np.any(l>0):raise ValueError('sign')
  ys.append(y);rs.append((g+l)/100);names.append(f['folder'])
 return np.stack(ys),np.stack(rs),names
def main():
 v=json.loads((D/'validation.json').read_text());w=json.loads((D/'weights.json').read_text())
 if sha(D/'weights.json')!=v['weights_sha']:raise ValueError('frozen weights')
 y,r,names=external();p=predict(y,r,w);yy=y[:,20:]
 m={k:metric(q,yy) for k,q in p.items()}
 rng=np.random.default_rng(1214);ix=rng.integers(len(y),size=(2000,len(y)));contr={}
 for a,b in [(w['selected'],'personal_markov'),('adaptive_pvl','pvl'),('adaptive_pvl','rw'),(w['selected'],'uniform')]:
  d=(loss(p[a],yy)-loss(p[b],yy)).mean(1);contr[a+'-'+b]=[float(d.mean()),*np.quantile(d[ix].mean(1),[.025,.975]).tolist()]
 ty,_=source(trainnames);vy,_=source(valnames)
 overlaps=[len({tuple(x) for x in y}&{tuple(x) for x in z}) for z in [ty,vy]]
 out=dict(external_doi='10.17632/2pw2m39yct.2',external_manifest_sha=sha(D/'external-manifest.json'),weights_sha=sha(D/'weights.json'),source_sha=sha(ZP),n=len(y),trials=int(yy.size),metrics=m,selected=w['selected'],contrasts=contr,exact_90_choice_overlap_train_val=overlaps,validation=v,status='PARTIAL_NO_PROMOTION',note='single external study; conditional participant bootstrap; rolling not open-loop')
 save(D/'receipt.json',out);print(json.dumps(out,indent=2))
if __name__=='__main__':main()
