import subprocess,json,hashlib,csv,io,urllib.request,concurrent.futures,pathlib,collections
ROOT=pathlib.Path(__file__).parent
REV='769186fe1b185fae16437f380bfebd56edf7acd7'; REPO='OpenNeuroDatasets/ds004636'
def check(x,msg):
 if not x:raise ValueError(msg)
tree=json.loads(subprocess.check_output(['gh','api','repos/'+REPO+'/git/trees/'+REV+'?recursive=1']))
check(not tree.get('truncated'),'tree')
by={}
for x in sorted(tree['tree'],key=lambda x:x['path']):
 p=x['path']
 if '_task-stroop_' in p and p.endswith('_events.tsv'):by.setdefault(p.split('/')[0],x)
people=sorted(by,key=lambda p:hashlib.sha256(p.encode()).hexdigest())
def fetch(p):
 x=by[p];b=urllib.request.urlopen('https://raw.githubusercontent.com/'+REPO+'/'+REV+'/'+x['path'],timeout=20).read()
 check(hashlib.sha1(('blob '+str(len(b))+'\0').encode()+b).hexdigest()==x['sha'],'blob')
 rows=list(csv.DictReader(io.StringIO(b.decode()),delimiter='\t'))
 return rows
def batch(ps):
 with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:return list(ex.map(fetch,ps))
if __name__=='__main__':
 rows=batch(people[:30])
 print('train only',len(rows),sum(map(len,rows)))
 print(collections.Counter((r['correct'],r['key_press'],r['response_time'] in ('n/a','')) for rr in rows for r in rr))
