import subprocess,json,hashlib,pathlib
p=pathlib.Path(__file__).parent
repo='Daisuke134/anicca'
parent='249473b15f05506e0d1bc34bb61e271e1a502cfe'
basebranch='research/comedy-replay-20261220-2055'
branch='research/comedy-task-20261220-2155'
run='2026-12-20-2155-task';prefix='comedy/research/'+run
def gh(path,body=None):
 cmd=['gh','api','repos/'+repo+'/'+path]
 if body is not None:cmd+=['--method','POST','--input','-']
 return json.loads(subprocess.check_output(cmd,input=None if body is None else json.dumps(body).encode()))
manifest=json.loads((p/'manifest.json').read_text());base=manifest['main']
assert gh('git/ref/heads/main')['object']['sha']==base
assert gh('git/ref/heads/'+basebranch)['object']['sha']==parent
assert (p/'run.exit').read_text().strip()=='0'
old=gh('git/commits/'+parent)
names=['experiment.py','summarize.py','publish.py','data.json','outputs.jsonl','manifest.json','metrics.json','train_metrics.json','run.exit','run.log','DATA-MODEL-CARD.md','audit.json','controller-tests.log','hf-manifest.json','prior-manifest.json','train-source.json','review.json']
receipt=dict(status='PARTIAL_NO_PROMOTION',main=base,parent=parent,manifest=manifest,metrics=json.loads((p/'metrics.json').read_text()),training=json.loads((p/'train_metrics.json').read_text()),holdout='NOT_RUN',voice='NOT_MEASURED',human_judge='NOT_RUN',personalization='NOT_RUN',intervention='NOT_RUN',publish=False,site_path='products/anicca-products/apps/landing/app/research/page.tsx',files={n:hashlib.sha256((p/n).read_bytes()).hexdigest() for n in names})
(p/'receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n')
files={prefix+'/'+n:(p/n).read_text() for n in names}
files['comedy/COMEDY-SKILL-TREE.md']=(p/'tree.md').read_text()
files['comedy/research/'+run+'.md']=(p/'report.md').read_text()
files['comedy/benchmarks/runs/'+run+'-receipt.json']=(p/'receipt.json').read_text()
tree=gh('git/trees',dict(base_tree=old['tree']['sha'],tree=[dict(path=k,mode='100644',type='blob',content=v) for k,v in files.items()]))
commit=gh('git/commits',dict(message='research(comedy): task-conditioned native 1.5B SFT pilot',tree=tree['sha'],parents=[parent]))
sha=commit['sha']
gh('git/refs',dict(ref='refs/heads/'+branch,sha=sha))
(p/'commit.sha').write_text(sha+'\n')
pr=gh('pulls',dict(title='research(comedy): task-conditioned native 1.5B SFT pilot',head=branch,base=basebranch,draft=True,body='PARTIAL / NO PROMOTION. 64 actual LoRA optimizer updates and 72 matched dev generations; no human gold labels, no independent holdout. Original fictional data only; no weights, no protected scripts, no site publication.'))
(p/'pr.json').write_text(json.dumps(dict(number=pr['number'],url=pr['html_url'],draft=pr['draft'],head=pr['head']['sha'],base=pr['base']['ref'])))
for target in ['comedy/benchmarks/runs/'+run+'-receipt.json','comedy/COMEDY-SKILL-TREE.md','comedy/research/'+run+'.md',prefix+'/outputs.jsonl',prefix+'/experiment.py',prefix+'/train_metrics.json']:
 rb=subprocess.check_output(['gh','api','repos/'+repo+'/contents/'+target+'?ref='+sha,'-H','Accept: application/vnd.github.raw+json'])
 assert rb==files[target].encode()
assert gh('git/ref/heads/'+branch)['object']['sha']==sha
assert gh('git/ref/heads/main')['object']['sha']==base
print(json.dumps(dict(commit=sha,pr=pr['html_url'],files=len(files),readback='6/6 PASS',main_readback=base)))
