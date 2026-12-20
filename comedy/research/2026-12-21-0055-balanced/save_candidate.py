import pathlib,json,hashlib,statistics,re,subprocess
p=pathlib.Path(__file__).parent
def read(n):return json.loads((p/n).read_text())
def write(n,o):(p/n).write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n')
def sha(n):return hashlib.sha256((p/n).read_bytes()).hexdigest()
a=[json.loads(l) for l in (p/'outputs.jsonl').read_text().splitlines()]
assert len(a)==152 and (p/'run.exit').read_text().strip()=='0'
stats=read('metrics.json');m=read('train_metrics.json');manifest=read('manifest.json')
assert sha('canonical-skill.md')==manifest['source_audit']['skills/comedy-agent/SKILL.md']
run='2026-12-21-0055-balanced';prefix='comedy/research/'+run
# Keep full canonical-prompt generations local, as they might contain protected script text.
ordinary=[x for x in a if not x['split'].endswith('_full')]
# Conservative screen; omit any suspected echo of protected scripts, private identifiers or URLs from the public draft.
blocked=re.compile(r'ピーポー|おもち34号|急性ひざ|救急指令センター|救急車|右折田|豆腐田|絹ごし3号|キュアピンク|https?://|[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}')
safe=[x for x in ordinary if not blocked.search(x['response'])]
(p/'public-outputs.jsonl').write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in safe))
report='# Balanced role SFT pilot — 2026-12-21\n\nPARTIAL / NO PROMOTION. One frozen 1.5B 4-bit model, three adapters, 24 updates each. All arms have 12 distinct examples, two passes, identical domains/premise families; role-specific responses and sequence lengths differ. Boke-only uses prior 12 synthetic cases; tsukkomi-only uses new original partner responses to the same premises; balanced uses one per premise, six each. Seed 44. No replay. Fresh 8 dev cases plus 20 prior dev, 8 compact role-instruction-off conditions and two full canonical Skill cases with explicit offline EVAL scope, 38 matched inputs × four models. Full canonical Skill is pinned by SHA and only two fresh cases; not a clean comparison of Skill only (wrapper also differs). 5/5 trusted-event controller regression, not voice or real danger detection.\n\n| arm | split | n | mean reference NLL | repeated output |\n|---|---|---:|---:|---:|\n'
for arm,ss in stats.items():
 for split,v in ss.items():report+=f"| {arm} | {split} | {v['n']} | {v['nll']:.4f} | {v['repeat']} |\n"
report+='\nNLL and repeated strings are diagnostic, not humor labels. No independent human or LLM judge. Fresh dev authored before training; historical semantic overlap not ruled out, and no independent holdout. Training exposures matched by examples/steps but not token length; role, prompt length and targets differ. Some targets may be imperfect, including T32 whose guest-horse inference is implicit rather than stated. Full canonical outputs retained locally, only screened original-task outputs are included in this public draft. No weights, private transcripts, protected scripts, external datasets, paid compute, production change or site publication.\n\nNext: improve paired training targets, larger role-balanced and persona-diverse training, counterbalanced human ratings of both roles, pair and episode evaluation, fixed independent holdout, retention checks, voice and personalization. Preserve stage cues and safety. Capture authorized rehearsal evidence immediately, without invented audience reactions.\n\nReferences: https://aclanthology.org/2026.emnlp-main.808/ (HumorGen: diverse cognitive personas and SFT; DPO/O-GRPO did not improve over SFT in their study); https://github.com/edwardajayi/HumorGen (external baseline candidate, not executed); https://aclanthology.org/2023.emnlp-main.898/ (diversity/repetition); https://github.com/CyberAgentAILab/oogiri-dataset-builder (MIT code not source data); https://arxiv.org/abs/2512.21494 (human ratings). HumorGen SFT adapter model card: https://huggingface.co/Jayi2424/HumorGen_SFT_7B (Apache-2.0 metadata, English, Qwen2.5-7B-Instruct required; no provider, not run). Six-axis Oogiri: https://arxiv.org/abs/2511.09133; Humor-Bench: https://github.com/ReubenNarad/Humor-Bench (third-party cartoons/captions). No external dataset acquisition or license clearance.\n'
(p/'report.md').write_text(report)
(p/'DATA-MODEL-CARD.md').write_text('Pinned MLX Qwen2.5-1.5B-Instruct-4bit; upstream Apache 2.0; three seed44 adapters stored locally, hashes in train metrics. Prior original synthetic boke + newly authored tsukkomi and fresh dev. No human preference or independent holdout. No protected scripts, third-party data or private transcripts added to dataset. Formal model/data release not approved. Full-skill raw outputs and weights remain local.\n')
tree=(pathlib.Path.home()/'comedy-cycle-20261220-2355-replication/tree.md').read_text()
tree+='\n## 2026-12-21 00:55 — S2/S3/S4 Balanced role coverage (candidate evidence only)\nNOT PROMOTED. Dependencies S0 stage/safety, S1 world grounding, S2 causal action, S3 contradiction detection and partner agency, S4 evaluation. Use paired premises and separately authored targets: boke preserves distorted goal and creates a concrete next event; tsukkomi points out the specific means/goal contradiction and yields. Compare role-only and balanced arms at matched example/step count, separate role NLL, blinded human pair ratings, repetition, and fresh/independent scenarios. Counterexamples: applause for normal helpful responses; a tsukkomi that invents an unstated event; claiming low NLL means funny; assuming boke-only transfers to tsukkomi. Seed44 pilot: 72 optimizer updates, 152 free generations; 38 matched input groups; trusted-event controller 5/5. See comedy/research/'+run+'.md. No human or independent holdout, no production adoption; immediate authorized rehearsal evidence capture remains required.\n'
(p/'tree.md').write_text(tree)
repo='Daisuke134/anicca'; parent='1ee55326153514d88ad167690c32e5a6219ffe58'; basebranch='research/comedy-replication-20261220-2355'; branch='research/comedy-balanced-20261221-0055'
def gh(path,body=None):
 cmd=['gh','api','repos/'+repo+'/'+path]
 if body is not None:cmd+=['--method','POST','--input','-']
 return json.loads(subprocess.check_output(cmd,input=None if body is None else json.dumps(body).encode()))
assert gh('git/ref/heads/'+basebranch)['object']['sha']==parent
names=['build_data.py','audit.py','experiment.py','summarize.py','save_candidate.py','data.json','prior-data.json','prior-manifest.json','manifest.json','audit.json','public-outputs.jsonl','metrics.json','train_metrics.json','train-nll-base.json','train-nll-boke_only.json','train-nll-tsukkomi_only.json','train-nll-balanced.json','token_exposure.py','token-exposure.json','controller-tests.log','controller.py','test_controller.py','run.exit','DATA-MODEL-CARD.md']+[arm+'/adapter_config.json' for arm in m]
receipt=dict(status='PARTIAL_NO_PROMOTION',main=manifest['main'],parent=parent,manifest=manifest,metrics=stats,training=m,token_exposure=read('token-exposure.json'),actual_generations=len(a),matched_groups=38,raw_local_sha=sha('outputs.jsonl'),public_generations=len(safe),full_skill_generations_local_only=8,holdout='NOT_RUN',human_judge='NOT_RUN',llm_judge='NOT_RUN',voice='NOT_MEASURED',personalization='NOT_RUN',intervention='NOT_RUN',publish=False,files={n:sha(n) for n in names})
write('receipt.json',receipt)
files={prefix+'/'+n:(p/n).read_text() for n in names}
files['comedy/COMEDY-SKILL-TREE.md']=tree
files['comedy/research/'+run+'.md']=report
files['comedy/benchmarks/runs/'+run+'-receipt.json']=(p/'receipt.json').read_text()
old=gh('git/commits/'+parent)
t=gh('git/trees',dict(base_tree=old['tree']['sha'],tree=[dict(path=k,mode='100644',type='blob',content=v) for k,v in files.items()]))
c=gh('git/commits',dict(message='research(comedy): role-balanced SFT candidate and matched evaluation',tree=t['sha'],parents=[parent]))['sha']
gh('git/refs',dict(ref='refs/heads/'+branch,sha=c))
(p/'commit.sha').write_text(c+'\n')
pr=gh('pulls',dict(title='research(comedy): balanced boke and tsukkomi SFT pilot',head=branch,base=basebranch,draft=True,body='PARTIAL / NO PROMOTION. 72 optimizer updates, 152 generations, 38 matched inputs. Candidate-only Skill Tree; no independent holdout or human evaluation. Full-Skill raw generations and weights kept local, no third-party text or protected scripts included, no site publication. Stacked on #10167.'))
write('pr.json',dict(number=pr['number'],url=pr['html_url'],draft=pr['draft'],head=pr['head']['sha']))
targets=['comedy/COMEDY-SKILL-TREE.md','comedy/research/'+run+'.md','comedy/benchmarks/runs/'+run+'-receipt.json',prefix+'/public-outputs.jsonl',prefix+'/train_metrics.json',prefix+'/experiment.py',prefix+'/data.json']
for x in targets:
 rb=subprocess.check_output(['gh','api','repos/'+repo+'/contents/'+x+'?ref='+c,'-H','Accept: application/vnd.github.raw+json'])
 assert rb==files[x].encode()
assert gh('git/ref/heads/'+branch)['object']['sha']==c
print(json.dumps(dict(commit=c,pr=pr['html_url'],files=len(files),readback='7/7 PASS',public_outputs=len(safe),main_readback=gh('git/ref/heads/main')['object']['sha']),ensure_ascii=False),flush=True)
