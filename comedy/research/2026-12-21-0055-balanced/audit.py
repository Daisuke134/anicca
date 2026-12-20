import json,pathlib,subprocess,hashlib
p=pathlib.Path(__file__).parent; old=json.loads((p/'prior-manifest.json').read_text())
repo='repos/Daisuke134/anicca/'
def gh(x,raw=False):
 return subprocess.check_output(['gh','api',repo+x]+(['-H','Accept: application/vnd.github.raw+json'] if raw else []))
main=json.loads(gh('git/ref/heads/main'))['object']['sha']
audit={}
for path,h in old['source_audit'].items():
 if path.startswith('issue'):
  x=json.loads(gh('issues/'+path[5:]));audit[path]={k:x[k] for k in ('title','state','updated_at')}
 else:
  b=gh('contents/'+path+'?ref='+main,True);audit[path]=hashlib.sha256(b).hexdigest()
site='products/anicca-products/apps/landing/app/research/page.tsx'
site_sha=hashlib.sha256(gh('contents/'+site+'?ref='+main,True)).hexdigest()
(p/'audit.json').write_text(json.dumps(dict(main=main,source_audit=audit,site_path=site,site_source_sha=site_sha,prior_source_match=audit==old['source_audit']),ensure_ascii=False,indent=2))
print(main,'source matches',audit==old['source_audit'])
