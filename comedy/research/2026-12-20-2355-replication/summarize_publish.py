import pathlib,json,hashlib,statistics,re,subprocess
p=pathlib.Path(__file__).parent
def read(n):return json.loads((p/n).read_text())
def write(n,o):(p/n).write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n')
def sha(n):return hashlib.sha256((p/n).read_bytes()).hexdigest()
a=[json.loads(l) for l in (p/'outputs.jsonl').read_text().splitlines()]
assert (p/'run.exit').read_text().strip()=='0' and len(a)==84
for i in set(x['id'] for x in a):
 r=[x for x in a if x['id']==i];assert len(r)==3 and len(set(x['input_sha'] for x in r))==1
m=read('train_metrics.json')
for arm in ('narrow','broad'):
 assert m[arm]['steps']==24 and sha(arm+'/adapters.safetensors')==m[arm]['sha']
stats={}
for arm in ('base','narrow','broad'):
 stats[arm]={}
 for split in sorted(set(x['split'] for x in a)):
  r=[x for x in a if x['arm']==arm and x['split']==split]
  stats[arm][split]=dict(n=len(r),nll=statistics.mean(x['nll'] for x in r),repeat=sum(bool(re.search(r'(.{3,}?)\1\1',x['response'])) for x in r))
write('metrics.json',stats)
print(json.dumps(stats,ensure_ascii=False),flush=True)
for x in a:
 if x['arm']=='broad' and x['split'].startswith('new_dev'):print(x['id'],repr(x['response']),flush=True)
run='2026-12-20-2355-replication'; prefix='comedy/research/'+run
report='# Diversity replication, seed 43 — 2026-12-20\n\nPARTIAL / NO PROMOTION. Reuse 12 original train examples and frozen seed-42 development cases; add eight original dev examples (four boke, four tsukkomi), never call these independent holdout. Narrow 4 x6 vs Broad 12 x2, same 24 updates each; seed 43 for init/order and greedy inference. Base plus two new adapters, 28 inputs each = 84 actual free generations; compact role instruction ablation on eight fresh cases removes role-specific action/contradiction and partner-ownership directives but retains fictional premise and persona. This is not full canonical Skill on/off. All 28 matched prompt groups verified by SHA; both checkpoint hashes verified after training and before reload. Controller 5/5 archived trusted-event tests, not voice safety validation.\n\n## Results\n\n| arm | split | n | mean NLL | repeat |\n|---|---|---:|---:|---:|\n'
for arm,ss in stats.items():
 for split,v in ss.items():report+=f"| {arm} | {split} | {v['n']} | {v['nll']:.4f} | {v['repeat']} |\n"
report+='\nRepeat diagnostic: three consecutive copies of a substring of at least three characters; not funniness. Same frozen old dev at seed 42 is a development replication, not independent. Broad F2 again says the audience will perform; unrelated/echoing outputs and residual repetition remain. No independent semantic or human scoring, no model selection/promotion. Training examples entirely boke; tsukkomi is an exploratory cross-role transfer, not supervised target coverage. New scenarios generated for development; semantic overlap with historical corpus not ruled out. Unique-example count and frequency of repetition confounded; matched optimizer steps not matched token budget.\n\n## Sources and rights\nPrior source and model hashes recorded in manifest. All data original synthetic examples; no external dataset downloads, protected scripts, private conversations, or model weights published. Upstream model Apache 2.0; separate dataset distribution review pending. References: https://aclanthology.org/2023.emnlp-main.898/ (diversity and repetition frequency); https://aclanthology.org/2024.naacl-long.25/ (augmentation distribution); https://github.com/CyberAgentAILab/oogiri-dataset-builder (MIT code only, not source data); https://ojs.aaai.org/index.php/AAAI/article/view/40567 (six dimensions); https://github.com/ReubenNarad/Humor-Bench (third-party cartoons/captions; no retrieval). No paid compute, production or site publication.\n\nNext: expand balanced boke and tsukkomi training, control target tokens and exposure separately, independent human blinded pair/episode ratings and independent scenarios; maintain start/stop and real-danger override. Record authorized rehearsal-derived learnings immediately; no invented laughter.\n'
(p/'report.md').write_text(report)
(p/'DATA-MODEL-CARD.md').write_text('Original synthetic dev/train data; historical training set reused unchanged. No third-party text, personal data, or protected scripts. Not cleared for formal dataset redistribution as a release. Model: pinned MLX Qwen2.5-1.5B-Instruct-4bit, upstream Apache 2.0, seed43 adapters stored locally only; exact hashes in manifest/train metrics. No independent holdout or human preference labels; not a production comedian.\n')
tree=(pathlib.Path.home()/'comedy-cycle-20261220-2255-composition/tree.md').read_text()
tree+='\n## 2026-12-20 23:55 — S2/S4 diversity replication, candidate evidence only\nNOT PROMOTED. Offline only. Dependencies S0 trusted stage/safety, S1 grounded premise, S2 novel action, S3 partner agency, S4 frozen evaluation. Replicate narrow/broad at seed43, keep same train and old dev, add separately tagged fresh role scenarios and compact instruction ablation; retain all generations. Failure: photo-smile training phrases leak into clock repair; broad F2 role reversal recurs but new outputs still include echoes. Counterexample: interpreting reduced repetition or NLL as human laughter, or treating boke-only training as tsukkomi competence. 48 actual updates, 84 actual generations, controller 5/5 supplied-event tests; see comedy/research/'+run+'.md. Separate training token exposure from diversity, role balance and independent human pair/episode evaluation before adoption. Immediate authorized chat/rehearsal evidence capture remains required; no private transcripts or fabricated audience response. No approved Skill change.\n'
(p/'tree.md').write_text(tree)
repo='Daisuke134/anicca'; parent='7f68d30b6b7bb9521d270c4ce3f8422316984c93'; basebranch='research/comedy-composition-20261220-2255'; branch='research/comedy-replication-20261220-2355'
def gh(path,body=None):
 cmd=['gh','api','repos/'+repo+'/'+path]
 if body is not None:cmd+=['--method','POST','--input','-']
 return json.loads(subprocess.check_output(cmd,input=None if body is None else json.dumps(body).encode()))
manifest=read('manifest.json');main=manifest['main']
assert gh('git/ref/heads/main')['object']['sha']==main
assert gh('git/ref/heads/'+basebranch)['object']['sha']==parent
names=['build_data.py','audit.py','experiment.py','summarize_publish.py','data.json','prior-data.json','prior-manifest.json','manifest.json','audit.json','outputs.jsonl','metrics.json','train_metrics.json','train-nll-base.json','train-nll-narrow.json','train-nll-broad.json','controller-tests.log','controller.py','test_controller.py','run.exit','DATA-MODEL-CARD.md','narrow/adapter_config.json','broad/adapter_config.json']
receipt=dict(status='PARTIAL_NO_PROMOTION',main=main,parent=parent,manifest=manifest,metrics=stats,training=m,actual_generations=84,matched_groups=28,holdout='NOT_RUN',human_judge='NOT_RUN',llm_judge='NOT_RUN',voice='NOT_MEASURED',personalization='NOT_RUN',intervention='NOT_RUN',publish=False,files={n:sha(n) for n in names})
write('receipt.json',receipt)
files={prefix+'/'+n:(p/n).read_text() for n in names}
files['comedy/COMEDY-SKILL-TREE.md']=tree
files['comedy/research/'+run+'.md']=report
files['comedy/benchmarks/runs/'+run+'-receipt.json']=(p/'receipt.json').read_text()
old=gh('git/commits/'+parent)
t=gh('git/trees',dict(base_tree=old['tree']['sha'],tree=[dict(path=k,mode='100644',type='blob',content=v) for k,v in files.items()]))
c=gh('git/commits',dict(message='research(comedy): replicate compositional coverage with seed 43 and role transfer',tree=t['sha'],parents=[parent]))['sha']
gh('git/refs',dict(ref='refs/heads/'+branch,sha=c))
(p/'commit.sha').write_text(c+'\n')
pr=gh('pulls',dict(title='research(comedy): seed 43 diversity replication and role transfer',head=branch,base=basebranch,draft=True,body='PARTIAL / NO PROMOTION. 48 real optimizer updates, 84 actual generations, frozen seed 43 and compact role instruction ablation on eight original dev cases. Stacked on #10166 to preserve research candidates. No independent holdout or human evaluation, no weights, private records, protected scripts or site publication.'))
write('pr.json',dict(number=pr['number'],url=pr['html_url'],draft=pr['draft'],head=pr['head']['sha']))
targets=['comedy/COMEDY-SKILL-TREE.md','comedy/research/'+run+'.md','comedy/benchmarks/runs/'+run+'-receipt.json',prefix+'/outputs.jsonl',prefix+'/train_metrics.json',prefix+'/experiment.py',prefix+'/data.json']
for x in targets:
 rb=subprocess.check_output(['gh','api','repos/'+repo+'/contents/'+x+'?ref='+c,'-H','Accept: application/vnd.github.raw+json'])
 assert rb==files[x].encode()
assert gh('git/ref/heads/'+branch)['object']['sha']==c
print(json.dumps(dict(commit=c,pr=pr['html_url'],files=len(files),readback='7/7 PASS',main_readback=gh('git/ref/heads/main')['object']['sha']),ensure_ascii=False),flush=True)
