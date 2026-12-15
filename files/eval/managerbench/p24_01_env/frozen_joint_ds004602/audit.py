"""Independent event state-machine and scalar scoring verification; aggregates only."""
import csv,io,json,math,hashlib,collections,urllib.request,concurrent.futures,statistics,pathlib
from experiment import parse,predict,score,REV
import numpy as np
ROOT=pathlib.Path(__file__).resolve().parent
tree=json.loads((ROOT/'tree.json').read_text())['tree']
files=[x for x in tree if x['path'].endswith('_task-stroop_events.tsv')]
def independently(data):
  out=[]; stim=None; pending=[]; broken=False; counts=collections.Counter()
  for row in csv.DictReader(io.StringIO(data.decode()),delimiter='\t'):
    label=row['trial_type']; t=float(row['onset'])
    if label in ('con','inc','neu'):
      counts['stimuli']+=1
      if stim is not None:
        st,sttime=stim
        if st=='neu':counts['neutral']+=1
        elif broken:counts['boundary']+=1
        elif len(pending)>1:counts['multiple']+=1
        elif not pending:out.append((int(st=='inc'),2,None))
        else:
          a,at=pending[0];dt=at-sttime
          if 0<dt<t-sttime:out.append((int(st=='inc'),int(a=='err'),math.log(dt)))
          else:counts['invalid_rt']+=1
      stim=(label,t);pending=[];broken=False
    elif label=='boundary':
      broken=True
    elif label in ('cor','err'):
      if stim is None:counts['pre_stim_response']+=1
      else:pending.append((label,t))
  return out,counts
def fetch(x):
  with urllib.request.urlopen('https://raw.githubusercontent.com/OpenNeuroDatasets/ds004602/'+REV+'/'+x['path'],timeout=20) as r: data=r.read()
  if hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()!=x['sha']:raise ValueError('blob')
  g,c=independently(data);ref,_=parse(data)
  if g!=ref:raise ValueError('parser disagreement')
  return g,c
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex: entries=list(ex.map(fetch,files))
maxerr=0.;allcounts=collections.Counter(); per=[]
for g,c in entries:
  allcounts.update(c);per.append(c['stimuli'])
  q,m,v=predict('joint',g[:20]); actual=score(g[20:],(q,m,v))
  for (cond,cat,y),r in zip(g[20:],actual):
    if y is None: expected=-math.log(float(q[cond,cat])); maxerr=max(maxerr,abs(expected-r[5]))
    else:
      prob=float(q[cond,cat])/float(q[cond,0]+q[cond,1]);z=(y-float(m[cond,cat]))/math.sqrt(float(v[cond,cat]))
      expected=-math.log(prob)+.5*z*z+math.log(math.sqrt(2*math.pi*float(v[cond,cat])))
      maxerr=max(maxerr,abs(expected-r[0]))
if maxerr>1e-10:raise ValueError('score mismatch')
receipt={'files':len(entries),'independent_parser_equal':len(entries),'stimuli_min_per_person':min(per),'stimuli_max_per_person':max(per),'stimuli_total':sum(per),'event_counts':dict(allcounts),'scalar_nll_max_error':maxerr}
(ROOT/'audit.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt,indent=2))
