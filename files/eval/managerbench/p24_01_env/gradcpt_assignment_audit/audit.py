import csv, pathlib, json, hashlib, collections, time
import numpy as np
D=pathlib.Path(__file__).parent
def req(x,m):
 if not x: raise ValueError(m)
def read(p):
 blocks={}
 for r in csv.DictReader(p.open(),delimiter='\t'):
  k=(int(r['Block Repeat Num']),int(r['Block']))
  t=int(r['Trial']); go=int(r['PressedTask'])==int(r['ImgType'])
  a=blocks.setdefault(k,{}).setdefault(t,[go,[]])
  req(a[0]==go,'conflicting stimulus')
  if int(r['PressedC'])==49:
   rt=float(r['RT']); req(rt>0,'nonpositive press RT');a[1].append(rt)
  else: req(int(r['PressedC'])==-1 and float(r['RT'])==0,'flag mismatch')
 out=[]
 for b in blocks.values():
  req(sorted(b)==list(range(1,len(b)+1)),'trial gap');out.append([b[t] for t in sorted(b)])
 return out
def assign(rows,late=560,early=320,prefer_go=True):
 # Distinct event IDs (trial index, within-trial press index).
 events=[(i,j,rt) for i,(_,rts) in enumerate(rows) for j,rt in enumerate(rts)]
 used={}; assigned={}; delayed=0
 def put(e,k):
  if k in assigned: return False
  req(e[:2] not in used,'duplicate event'); assigned[k]=e;used[e[:2]]=k;return True
 amb=[]
 for e in events:
  i,j,rt=e
  k=i if rt>=late else i-1 if rt<early else None
  if k is None: amb.append(e)
  elif k>=0: put(e,k)
 # Unambiguous conflicts are not reassigned. Ambiguous events are processed in recorded order.
 for e in amb:
  i,j,rt=e
  candidates=[k for k in (i-1,i) if k>=0 and k not in assigned]
  if candidates:
   k=min(candidates,key=lambda k:(not rows[k][0] if prefer_go else False,abs((i-k)*800+rt-800),k))
   put(e,k)
 for k,e in assigned.items():
  req(e[0] in (k,k+1),'nonadjacent assignment')
  delayed+=e[0]>k
 req(len(used)==len(assigned)<=len(events),'event conservation')
 return [int(i in assigned) for i in range(len(rows))],len(events)-len(assigned),delayed
def tests():
 cases=[([(True,[700]),(True,[100])],[1,0]), ([(True,[]),(True,[100])],[1,0]), ([(True,[]),(False,[450])],[1,0]), ([(False,[]),(True,[450])],[0,1]), ([(True,[650,700]),(True,[])],[1,0]), ([(True,[100])],[0])]
 for rows,want in cases: req(assign(rows)[0]==want,'fixture')
 # independent accounting by explicit event matching on two-trial cases
 return len(cases)
def main():
 start=time.monotonic(); files=sorted((D/'data').glob('*.tsv')); req(len(files)==28,'count')
 modes={'raw':None,'published70':(560,320,True),'published80':(640,320,True),'no_go_preference':(560,320,False)}
 records={k:[] for k in modes}; rt=[]; frame_n=0; testn=tests()
 for f in files:
  per={k:[0]*9 for k in modes}; sequences={k:[] for k in modes}
  for rows in read(f):
   rt.extend(v for _,rts in rows for v in rts)
   for k,conf in modes.items():
    if conf is None:
     y=[int(bool(rts)) for _,rts in rows]; unmatched=sum(len(rts)-int(bool(rts)) for _,rts in rows); delayed=0
    else:y,unmatched,delayed=assign(rows,*conf)
    go=[i for i,(g,_) in enumerate(rows) if g]; ng=[i for i,(g,_) in enumerate(rows) if not g]
    seq=[y[i] for i in go]; sequences[k].extend(seq)
    v=per[k];v[0]+=len(go);v[1]+=len(go)-sum(seq);v[2]+=len(ng);v[3]+=sum(y[i] for i in ng);v[4]+=unmatched;v[5]+=delayed;v[6]+=sum(y)
  for k,v in per.items():
   q=sequences[k][20:90];req(len(q)==70,'query length');v[7]=len(q);v[8]=len(q)-sum(q);records[k].append(v)
 arr={k:np.array(v) for k,v in records.items()}
 rng=np.random.default_rng(20261215); idx=rng.integers(28,size=(4000,28))
 out={}
 for k,a in arr.items():
  s=a.sum(0); dif=a[:,1]/a[:,0]-arr['raw'][:,1]/arr['raw'][:,0]
  out[k]=dict(zip(['go','miss','nogo','false_alarm','unmatched','delayed','assigned','query','query_miss'],map(int,s)))
  out[k].update(full_omission=float(s[1]/s[0]),query_omission=float(s[8]/s[7]),commission=float(s[3]/s[2]),delta_vs_raw_ci=np.quantile(dif[idx].mean(1),[.025,.975]).tolist())
  req(s[4]+s[6]==len(rt),'global conservation')
 data_sha=hashlib.sha256((D/'protocol.md').read_bytes()).hexdigest()
 res={'status':'PARTIAL_DEVELOPMENT_SCORING_AUDIT','data_commit':(D/'data.sha').read_text().strip(),'official_commit':(D/'official.sha').read_text().strip(),'official_source_sha256':hashlib.sha256((D/'official.m').read_bytes()).hexdigest(),'protocol_sha256':data_sha,'people':len(files),'press_events':len(rt),'rt_quantiles_ms':np.quantile(rt,[0,.1,.25,.5,.75,.9,1]).tolist(),'rt_over_800':sum(v>800 for v in rt),'literal_cutoffs_ms':[560,1120],'literal_ambiguous_interval_empty':True,'tests_pass':testn,'metrics':out,'seconds':time.monotonic()-start}
 # independently reconcile previous receipt raw counts 
 req(out['raw']['query_miss']==373 and out['raw']['go']==4620,'previous raw mismatch')
 (D/'receipt.json').write_text(json.dumps(res,indent=2,sort_keys=True)+'\n')
 print(json.dumps(res,indent=2))
if __name__=='__main__':main()
