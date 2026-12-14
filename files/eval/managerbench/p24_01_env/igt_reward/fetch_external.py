import pathlib,json,urllib.request,hashlib,concurrent.futures
D=pathlib.Path(__file__).resolve().parent
assert (D/'weights.json').exists()
fs=json.loads((D/'folders.json').read_text())
assert len(fs)==59
out=D/'external';out.mkdir(exist_ok=True,mode=0o700)
def get(u): 
 with urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Anicca research reproducibility','Accept':'application/vnd.mendeley-public-dataset.1+json, */*'}),timeout=20) as r:return r.read()
def run(f):
 url='https://data.mendeley.com/public-api/datasets/2pw2m39yct/files?folder_id='+f['id']+'&version=2'
 a=json.loads(get(url));r=[x for x in a if x['filename']=='IGT.csv'];assert len(r)==1
 c=r[0]['content_details'];data=get(c['download_url']);h=hashlib.sha256(data).hexdigest()
 assert h==c['sha256_hash'] and len(data)==c['size']
 (out/(f['name']+'.csv')).write_bytes(data)
 return {'folder':f['name'],'file':r[0]['id'],'sha256':h,'bytes':len(data)}
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as e:
 results=list(e.map(run,fs))
(D/'external-manifest.json').write_text(json.dumps(results,sort_keys=True,indent=2)+'\n')
import csv,io
p=sorted(out.glob('*.csv'))[0];lines=list(csv.reader(io.StringIO(p.read_text())))
print('verified',len(results),'bytes',sum(x['bytes'] for x in results),'header',lines[0],'rows first',len(lines)-1)
