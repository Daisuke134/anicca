import subprocess,json,hashlib,pathlib
p=pathlib.Path(__file__).parent
repo='Daisuke134/anicca'
parent='a3254331cc7b4b88aceef1ae70c50f791495f21c'
basebranch='research/comedy-task-20261220-2155'
branch='research/comedy-composition-20261220-2255'
run='2026-12-20-2255-composition';prefix='comedy/research/'+run
def gh(path,body=None):
 cmd=['gh','api','repos/'+repo+'/'+path]
 if body is not None:cmd+=['--method','POST','--input','-']
 return json.loads(subprocess.check_output(cmd,input=None if body is None else json.dumps(body).encode()))
manifest=json.loads((p/'manifest.json').read_text());base=manifest['main']
assert gh('git/ref/heads/main')['object']['sha']==base
assert gh('git/ref/heads/'+basebranch)['object']['sha']==parent
assert (p/'run.exit').read_text().strip()=='0'
old=gh('git/commits/'+parent)
names=['build_data.py','experiment.py','summarize.py','publish.py','data.json','outputs.jsonl','manifest.json','metrics.json','train_metrics.json','train-nll-base.json','train-nll-narrow.json','train-nll-broad.json','run.exit','run.log','DATA-MODEL-CARD.md','audit.json','controller-tests.log','controller.py','test_controller.py','prior-manifest.json','review.json','narrow/adapter_config.json','broad/adapter_config.json']
receipt=dict(status='PARTIAL_NO_PROMOTION',main=base,parent=parent,manifest=manifest,metrics=json.loads((p/'metrics.json').read_text()),training=json.loads((p/'train_metrics.json').read_text()),holdout='NOT_RUN',voice='NOT_MEASURED',human_judge='NOT_RUN',llm_judge='NOT_RUN',personalization='NOT_RUN',intervention='NOT_RUN',publish=False,site_path='products/anicca-products/apps/landing/app/research/page.tsx',site_source_sha=hashlib.sha256((p/'source/products/anicca-products/apps/landing/app/research/page.tsx').read_bytes()).hexdigest(),files={n:hashlib.sha256((p/n).read_bytes()).hexdigest() for n in names})
(p/'receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n')
files={prefix+'/'+n:(p/n).read_text() for n in names}
files['comedy/COMEDY-SKILL-TREE.md']=(p/'tree.md').read_text()
files['comedy/research/'+run+'.md']=(p/'report.md').read_text()
files['comedy/benchmarks/runs/'+run+'-receipt.json']=(p/'receipt.json').read_text()
tree=gh('git/trees',dict(base_tree=old['tree']['sha'],tree=[dict(path=k,mode='100644',type='blob',content=v) for k,v in files.items()]))
commit=gh('git/commits',dict(message='research(comedy): matched compositional coverage SFT pilot',tree=tree['sha'],parents=[parent]))
sha=commit['sha']
gh('git/refs',dict(ref='refs/heads/'+branch,sha=sha))
(p/'commit.sha').write_text(sha+'\n')
pr=gh('pulls',dict(title='research(comedy): matched compositional coverage SFT pilot',head=branch,base=basebranch,draft=True,body='PARTIAL / NO PROMOTION. Current main source audit pinned at '+base+'; stacked on #10164 to preserve the candidate tree and earlier evidence. 48 real LoRA optimizer updates and 36 matched dev generations. No independent human labels or holdout. Only original synthetic examples and research code; no weights, private records, protected scripts, or site publication.'))
(p/'pr.json').write_text(json.dumps(dict(number=pr['number'],url=pr['html_url'],draft=pr['draft'],head=pr['head']['sha'],base=pr['base']['ref'])))
for target in ['comedy/benchmarks/runs/'+run+'-receipt.json','comedy/COMEDY-SKILL-TREE.md','comedy/research/'+run+'.md',prefix+'/outputs.jsonl',prefix+'/experiment.py',prefix+'/train_metrics.json',prefix+'/data.json']:
 rb=subprocess.check_output(['gh','api','repos/'+repo+'/contents/'+target+'?ref='+sha,'-H','Accept: application/vnd.github.raw+json'])
 assert rb==files[target].encode()
assert gh('git/ref/heads/'+branch)['object']['sha']==sha
now=gh('git/ref/heads/main')['object']['sha']
print(json.dumps(dict(commit=sha,pr=pr['html_url'],files=len(files),readback='7/7 PASS',main_readback=now,main_unchanged=now==base)))
