import csv, json, hashlib, pathlib, concurrent.futures, urllib.request, time, collections, sys, itertools
D=pathlib.Path(__file__).parent
def req(x,msg):
 if not x: raise ValueError(msg)
# Reuse the exact pinned assignment functions; exclude the old NumPy-only aggregation.
src=(D/'prior-audit.py').read_text()
exec(compile(src.split('def main():')[0].replace('import numpy as np',''), 'prior-audit.py','exec'))
REV='70db5b19189043462a46772e814d70d252e8844d'
BASE='https://raw.githubusercontent.com/OpenNeuroDatasets/ds006040/'+REV+'/'
def blob(b): return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def available(i,n,closed=False):
 if type(i) is not int or type(n) is not int or not 0<=i<n: raise ValueError('invalid trial/completed count')
 return i+2<n or closed
def time_gate(event_time,label_available_time,prediction_time):
 # Integer nanoseconds from a verified common clock only. None fails closed.
 if any(type(x) is not int for x in (event_time,label_available_time,prediction_time)): return False
 return 0<=event_time<=label_available_time<=prediction_time
def selftests():
 fixture=[(True,[]),(True,[450]),(True,[100])]
 req(assign(fixture[:2])[0][0]==0 and assign(fixture)[0][0]==1,'one-lag counterexample')
 req(not available(0,2) and available(0,3),'lag')
 req(available(0,1,True) and not available(0,1),'terminal')
 for args,w in [((0,1,1),True),((0,2,1),False),((0,None,1),False),((2,1,3),False),((True,1,2),False),((-1,1,2),False),((0,1,0),False)]:
  req(time_gate(*args)==w,'time gate')
 # Exhaustive small input alphabet, 4 physical trials, both Go and NoGo.
 cases=0
 for seq in itertools.product([(g,list(r)) for g in [False,True] for r in [(),(100,),(450,),(700,),(100,450),(450,700)]],repeat=4):
  full=assign(seq)[0]
  req(assign(seq[:3])[0][0]==full[0],'exhaustive lag2')
  cases+=1
 return cases
def main():
 start=time.monotonic(); data=json.loads((D/'tree.json').read_text())
 req(not data.get('truncated'),'truncated tree')
 entries={x['path']:x for x in data['tree'] if x['path'].endswith('_beh.tsv')}
 der={k:v for k,v in entries.items() if k.startswith('derivatives/')}
 req(len(der)==168 and len(entries)==336,'pair count')
 req(all(v['sha']==entries[k[12:]]['sha'] for k,v in der.items()),'nonidentical derivative')
 paths=sorted(k for k in entries if not k.startswith('derivatives/') or 'GRADOFF' in k)
 dest=D/'data';dest.mkdir(exist_ok=True)
 def fetch(k):
  p=dest/k.replace('/','__')
  if p.exists(): b=p.read_bytes()
  else:
   with urllib.request.urlopen(BASE+k,timeout=25) as f: b=f.read()
   req(blob(b)==entries[k]['sha'],'hash mismatch')
   p.write_bytes(b)
  req(blob(b)==entries[k]['sha'],'hash mismatch')
  return k
 with concurrent.futures.ThreadPoolExecutor(max_workers=8) as e: done=list(e.map(fetch,paths))
 print('verified downloads',len(done),flush=True)
 req(all((dest/k.replace('/','__')).read_bytes()==(dest/k[12:].replace('/','__')).read_bytes() for k in der if 'GRADOFF' in k),'pair bytes')
 agg=collections.defaultdict(lambda:collections.Counter())
 prefix={str(i):collections.Counter() for i in range(3)}
 eligible=collections.Counter()
 for k in sorted(entries):
  if k.startswith('derivatives/'): continue
  p=dest/k.replace('/','__'); session=k.split('_task-')[1].replace('_beh.tsv','')
  a=agg[session];a['files']+=1
  for rows in read(p):
   full,unmatched,delayed=assign(rows)
   a['trials']+=len(rows); a['go']+=sum(g for g,_ in rows);a['nogo']+=sum(not g for g,_ in rows)
   a['raw_miss']+=sum(g and not r for g,r in rows)
   a['assigned_miss']+=sum(g and not y for (g,_),y in zip(rows,full))
   a['raw_commission']+=sum(not g and bool(r) for g,r in rows)
   a['assigned_commission']+=sum(not g and y for (g,_),y in zip(rows,full))
   a['press_records']+=sum(len(r) for _,r in rows);a['delayed']+=delayed;a['unmatched']+=unmatched
   if 'GRADOFF' not in k: continue
   for n in range(1,len(rows)+1):
    prev=assign(rows[:n])[0]
    for lag in range(3):
     i=n-1-lag
     if i>=0:
      c=prefix[str(lag)];c['compared']+=1;c['changed']+=prev[i]!=full[i]
      if rows[i][0]:c['go_compared']+=1;c['go_changed']+=prev[i]!=full[i]
    for i in range(n-2):
     eligible['compared']+=1;eligible['changed']+=prev[i]!=full[i]
 req(eligible['changed']==0,'two-lag prefix failure')
 req(agg['GRADOFF_run-1']['raw_miss']==1001 and agg['GRADOFF_run-1']['assigned_miss']==620,'prior counts')
 out={'status':'PARTIAL_SCORING_PROVENANCE_BLOCKED','dataset_commit':REV,'tree_pairs':len(der),'identical_blob_pairs':len(der),'downloaded_verified_files':len(done),'duplicate_pair_bytes_verified':28,'sessions':{k:dict(v) for k,v in agg.items()},'prefix_lag':{k:dict(v) for k,v in prefix.items()},'eligible_prefix':dict(eligible),'exhaustive_cases':selftests(),'protocol_sha256':hashlib.sha256((D/'protocol.md').read_bytes()).hexdigest(),'prior_code_sha256':hashlib.sha256((D/'prior-audit.py').read_bytes()).hexdigest(),'python':sys.version.split()[0],'seconds':time.monotonic()-start}
 (D/'receipt.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n')
 print(json.dumps(out,sort_keys=True),flush=True)
if __name__=='__main__':main()
