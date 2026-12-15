import pathlib,subprocess,json,hashlib,urllib.request,concurrent.futures,csv,io,math,collections
R=pathlib.Path(__file__).parent;REV='def70580b0765e3f4a70fbe979167b7a44422eed';REPO='OpenNeuroDatasets/ds007022'
def check(x,m):
 if not x:raise ValueError(m)
tree=json.load(open(R/'tree.json'));check(not tree.get('truncated'),'tree');by={x['path'].split('/')[0]:x for x in tree['tree'] if '/ses-0/beh/' in x['path'] and x['path'].endswith('task-Stroop_events.tsv')};people=sorted(by,key=lambda x:hashlib.sha256(x.encode()).hexdigest())
def get(pid):
 x=by[pid];b=urllib.request.urlopen('https://raw.githubusercontent.com/'+REPO+'/'+REV+'/'+x['path'],timeout=20).read();check(hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==x['sha'],'hash');rows=list(csv.DictReader(io.StringIO(b.decode()),delimiter='\t'));out=[];audit=collections.Counter()
 for i,r in enumerate(rows):
  typ=r['trial_type'];cond=r['stroop_condition']
  if typ not in ('INK','COLOR_NAME'):continue
  check(cond in ('Neutral','Incongruent'),'context');c=2*(typ=='COLOR_NAME')+(cond=='Incongruent');a={'hit':0,'incorrect':1,'miss':2}[r['response_type']];on=float(r['onset']);dur=float(r['duration']);resp=[]
  for s in rows[i+1:]:
   if s['trial_type']!='RESPONSE':break
   resp.append(s)
  y=None
  if a!=2:
   check(len(resp)==1,'response count');s=resp[0];rt=float(s['onset'])-on;check(0<rt<=dur+0.001,'RT bounds');color=s['response_color'];expected=r['stim_color(eng)' if typ=='INK' else 'stim_text(eng)'];check((color==expected)==(a==0),'label independent color mismatch');y=math.log(rt);audit['color_checked']+=1
  else:
   check(not any(s['response_color'] not in ('n/a','') for s in resp),'miss has color');audit['explicit_miss']+=1
  out.append((int(c),a,y,on,on+dur));audit['main_trials']+=1
 check(len(out)>20 and all(x[3]<z[3] and x[4]<=z[3]+.001 for x,z in zip(out,out[1:])),'temporal boundary')
 return [x[:3] for x in out],dict(audit)
def batch(ps):
 with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:return list(ex.map(get,ps))
if __name__=='__main__':
 for g in [people[:36]]:
  x=batch(g);print('train',len(x),collections.Counter(len(z[0]) for z in x),dict(sum((collections.Counter(z[1]) for z in x),collections.Counter())))
