import json,pathlib,hashlib,statistics,subprocess
p=pathlib.Path(__file__).parent
rows=[json.loads(x) for x in (p/'outputs.jsonl').read_text().splitlines()]
assert len(rows)==36 and (p/'run.exit').read_text().strip()=='0'
for i in {r['id'] for r in rows}:
 assert len({r['input_sha'] for r in rows if r['id']==i})==1
tm=json.loads((p/'train_metrics.json').read_text())
for a,t in tm.items():
 assert hashlib.sha256((p/a/'adapters.safetensors').read_bytes()).hexdigest()==t['sha']
# unblinded content review, explicit central contradiction or new action. No humor scores.
general_correct={'base':[1,1,1,1,0,1],'comedy_only':[1,1,1,1,1,1],'replay':[1,1,0,1,0,1]}
m={}
for a in ['base','comedy_only','replay']:
 c=[r for r in rows if r['arm']==a and r['role']!='general']; g=[r for r in rows if r['arm']==a and r['role']=='general']
 m[a]=dict(comedy_nll=statistics.mean(r['nll'] for r in c),general_nll=statistics.mean(r['nll'] for r in g),strict_comedy=0,comedy_n=6,general_correct=sum(general_correct[a]),general_n=6,general_correct_by_id=general_correct[a],generation_seconds=sum(r['seconds'] for r in c+g),thanks_count=sum('ありがとうございます' in r['response'] for r in c))
(p/'metrics.json').write_text(json.dumps(m,indent=2)+'\n')
print(json.dumps(m,indent=2))
report='''# Qwen2.5-1.5B MLX mixed-objective SFT pilot (2026-12-20 JST)
CANDIDATE ONLY / NO PROMOTION. Fresh 4-bit base from mlx-community/Qwen2.5-1.5B-Instruct-4bit revision 8b403126fc14f14cfc99bb4cfa72ecbc129ea677, official LFS SHA verified. Native MLX 0.29.1 mlx-lm on existing Mac mini; 1,318,912 trainable LoRA parameters, rank 8, scale 8, last 4 layers, Adam 2e-5, 16 updates per arm, seed 42. Two new adapters saved and reloaded. 8 fictional comedy train + 8 generic train; 6 comedy dev + 6 generic dev, not independent holdout. Same comedy exposure and order; loss (C+wG)/(1+w), w=0 vs 1; effective comedy-gradient weight differs and realized compute not matched. Generic examples are newly authored, not original pretraining replay. Generic dev includes similar task families, e.g. addition, antonym, state change, weekday; only exact strings differ. Semantic contamination against full historical corpus unverified. No third-party data; public release OFF.
'''
report+='\n| Arm | Comedy target NLL | General target NLL | Strict comedy | General correctness |\n|---|---:|---:|---:|---:|\n'
for a,v in m.items():report+=f"| {a} | {v['comedy_nll']:.6f} | {v['general_nll']:.6f} | 0/6 | {v['general_correct']}/6 |\n"
report+='''\nTeacher-forced mean completion-token NLL averaged over six items, not calibrated human preferences. General rubric: count contradictions as incorrect, including the contradictory one-each/three-each division output; replay predicts ice instead of steam. Comedy rubric: new concrete causally appropriate action or explicit contradiction, not merely agreement, restatement or generic refusal. All 18 comedy outputs failed this nonblind researcher rubric. Replay generated thanks on four of six comedy dev items. NLL reduction does not establish general capability retention; small matched task-family diagnostic only. No independent judge, no human or laughter measurement, no personalization or intervention. All 36 actual generations and per-item NLL saved. One short role-specific prompt only, not full Skill factorial. Fixed controller 5/5 (trusted metadata, not voice or real emergency detection). Main source readback 12 docs+2 issues; no new Dec18 feedback in directory; canonical Skill v0.11 unchanged, Skill Tree absent on main but previous candidate exists in stacked branch. Preserve duo, human starts, phone role, turn yield, partner owns punchline, peak stop, genuine danger override. No protected script edits. Immediate authorized feedback recording remains policy. Site source path products/anicca-products/apps/landing/app/research/page.tsx verified, no deployment.
References: https://arxiv.org/abs/2403.08763 (continual pretraining, not direct reproduction); https://huggingface.co/mlx-community/Qwen2.5-1.5B-Instruct-4bit ; https://github.com/CyberAgentAILab/oogiri-dataset-builder (MIT code excludes data); https://arxiv.org/abs/2511.09133 ; https://arxiv.org/abs/2512.21494 ; https://github.com/ReubenNarad/Humor-Bench (no corpus ingested).
Next: freeze a larger domain-disjoint dev and independent holdout; match unnormalized comedy coefficient and vary retention weight; assess style leakage and robust recognition using human gold labels before DPO. No promotion.
'''
(p/'report.md').write_text(report)
(p/'DATA-MODEL-CARD.md').write_text('''# Internal model and data card
Base: mlx-community/Qwen2.5-1.5B-Instruct-4bit, Apache-2.0 per pinned HF API metadata, upstream Qwen license applies. Adapters local only; SHA and training logs in train_metrics.json. No third-party works or personal data. Original synthetic examples for this internal study; public license not assigned; publication clearance pending. No human preference labels. Not a released model or safety system. Training 16 examples, dev 12, no independent holdout. NLL is target likelihood, not humor or calibrated preference. No external posting, no live intervention, publish OFF. Reproduce via experiment.py in directory with pinned model files, audit.json, hf-manifest.json and MLX environment; read config and hashes in manifest.json. No weights uploaded.
''')
(p/'tree.md').write_text(pathlib.Path('/private/tmp/comedy-1955.WskCPq/tree.md').read_text()+'''
### S4 candidate: Separate retention from comic-action acquisition (2026-12-20 20:55)
Status: candidate / no promotion. Dependencies S1 world grounding, S2 action, S3 contradiction, S4 matched comparison. Use when a specialist adapter may distort general generation. Freeze examples, match optimizer updates and comedy exposure, mix general targets, save reloadable adapters, evaluate both teacher-forced target NLL and free generation; do not treat NLL as funniness. Counterexample: mixed-objective arm lowered generic target NLL but generated "ありがとうございます" in four of six comedy contexts; no comic success. General state-change and arithmetic failures remain. Next isolate objective weight and task-family overlap, independent human gold and stage gates; only adopt after evidence. Evidence: comedy/research/2026-12-20-2055-replay.md and corresponding receipt. Protected scripts and canonical Skill unchanged. Record new authorized rehearsal/chat evidence immediately with provenance; never invent audience reactions.
''')
