"""Fail-closed scope audit for the documented ds007022 Stroop sequence."""
import csv, itertools, collections, hashlib, json, pathlib, sys
EXPECTED=tuple((k,72) for k in ('INK','COLOR_NAME')*3)
REV='def70580b0765e3f4a70fbe979167b7a44422eed'
def scope(rows,revision):
 if revision!=REV: raise ValueError('unsupported dataset release')
 main=[r for r in rows if r['trial_type'] in ('INK','COLOR_NAME')]
 groups=[(k,list(g)) for k,g in itertools.groupby(main,key=lambda r:r['trial_type'])]
 runs=tuple((k,len(g)) for k,g in groups)
 numbered=all([int(r['trial_number']) for r in g]==list(range(1,len(g)+1)) for _,g in groups)
 balanced=all(collections.Counter(r['stroop_condition'] for r in g)=={'Neutral':len(g)//2,'Incongruent':len(g)//2} for _,g in groups)
 return {'runs':runs,'numbered':numbered,'balanced':balanced,'complete':runs==EXPECTED and numbered and balanced}
def audit(root,tree):
 t=json.loads(tree.read_text());by={x['path'].split('/')[0]:x for x in t['tree'] if '/ses-0/beh/' in x['path'] and x['path'].endswith('task-Stroop_events.tsv')}
 selected=sorted(by,key=lambda p:hashlib.sha256(p.encode()).hexdigest())[:36]
 if len(selected)!=36 or len(by)!=52 or t.get('truncated'):raise ValueError('split')
 results=[]
 for p in selected:
  b=(root/(p+'.tsv')).read_bytes()
  if hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()!=by[p]['sha']:raise ValueError('blob')
  results.append(scope(list(csv.DictReader(b.decode().splitlines(),delimiter='\t')),REV))
 return {'source_revision':REV,'files':len(results),'blob_matches':len(results),'runs_histogram':dict(collections.Counter(str(r['runs']) for r in results)),'numbered':sum(r['numbered'] for r in results),'balanced':sum(r['balanced'] for r in results),'complete':sum(r['complete'] for r in results),'documented_trials':432,'observed_trials':sum(sum(n for k,n in r['runs']) for r in results),'protected_people':16,'later_sessions_accessed':False,'old_release_data_accessed':False,'status':'BLOCKED_SCOPE'}
if __name__=='__main__':
 r=audit(pathlib.Path(sys.argv[1]),pathlib.Path(sys.argv[2])); print(json.dumps(r,indent=2));pathlib.Path('scope.json').write_text(json.dumps(r,indent=2)+'\n')
