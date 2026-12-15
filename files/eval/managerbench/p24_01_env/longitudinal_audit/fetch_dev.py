"""Reproduce the 36-person development-only acquisition, not the held 16."""
import pathlib,subprocess,hashlib,urllib.request,concurrent.futures
R=pathlib.Path(__file__).parent
if not (R/'tree.json').exists():
 (R/'tree.json').write_bytes(subprocess.check_output(['gh','api','repos/OpenNeuroDatasets/ds007022/git/trees/def70580b0765e3f4a70fbe979167b7a44422eed?recursive=1']))
import fetch_dynamic as f
root=R/'baseline_dev';root.mkdir(exist_ok=True)
def one(pid):
 x=f.by[pid];b=urllib.request.urlopen('https://raw.githubusercontent.com/'+f.REPO+'/'+f.REV+'/'+x['path'],timeout=20).read()
 if hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()!=x['sha']:raise ValueError('blob')
 (root/(pid+'.tsv')).write_bytes(b)
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:list(ex.map(one,f.people[:36]))
print('Verified 36 baseline development files only')

