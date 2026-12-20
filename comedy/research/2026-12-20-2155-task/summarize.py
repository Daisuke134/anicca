import pathlib,json,statistics as st,hashlib,collections
p=pathlib.Path(__file__).resolve().parent
r=[json.loads(x) for x in (p/"outputs.jsonl").read_text().splitlines()]
assert len(r)==72 and (p/"run.exit").read_text().strip()=="0"
assert len({(x["arm"],x["tag"],x["id"]) for x in r})==72
for tag in (False,True):
 for id in {x["id"] for x in r}:
  assert len({x["input_sha"] for x in r if x["tag"]==tag and x["id"]==id})==1
groups=collections.defaultdict(list)
for x in r:groups[x["arm"],x["tag"]].append(x)
# Nonblind manual review of all 48 comedy outputs and 24 general responses. Strict rubric:
# novel concrete action tied to correction (boke); explicit central contradiction (tsukkomi).
# No item passed. General answers all correct; not a broad ability benchmark.
metrics={}
review=[]
for (arm,tag),xs in groups.items():
 c=[x for x in xs if x["role"]!="general"];g=[x for x in xs if x["role"]=="general"]
 metrics[arm+"_"+str(int(tag))]=dict(comedy_nll=st.mean(x["nll"] for x in c),general_nll=st.mean(x["nll"] for x in g),boke_nll=st.mean(x["nll"] for x in c if x["role"]=="boke"),tsukkomi_nll=st.mean(x["nll"] for x in c if x["role"]=="tsukkomi"),strict_comedy=0,comedy_n=8,general_correct=4,general_n=4,training_fragment_marker=sum(any(t in x["response"] for t in ["会議室に改名","食材も","永遠に出られない","待ち合わせ場所"]) for x in c),dewa_dewa=sum("ではでは" in x["response"] for x in c),thanks=sum("ありがとうございます" in x["response"] for x in c),seconds=sum(x["seconds"] for x in xs))
 for x in xs:review.append(dict(arm=arm,tag=tag,id=x["id"],strict_pass=x["role"]=="general",review="correct generic response" if x["role"]=="general" else "no concrete role-specific causal action or central contradiction; see raw output"))
(p/"metrics.json").write_text(json.dumps(metrics,ensure_ascii=False,indent=2)+"\n")
(p/"review.json").write_text(json.dumps(review,ensure_ascii=False,indent=2)+"\n")
report="""# Task-conditioned native MLX SFT pilot (2026-12-20 JST)
PARTIAL / NO PROMOTION. Reuse verified MLX Qwen2.5-1.5B-Instruct-4bit revision 8b403126fc14f14cfc99bb4cfa72ecbc129ea677. Prior original synthetic 8 comedy + 8 general training examples, same ordering, seed, adapter rank 8 scale 8 last four layers, Adam 2e-5; 32 updates per arm, objective C + 0.25G unchanged. Only mode prefix differs during training. Cross at inference with prefix absent/present, including frozen base. 8 newly authored comedy dev and 4 general dev, 72 actual generations; no holdout. All 24 matched input groups hash-identical across models at each prefix level. Both adapters saved and hash-verified before reload. No new paid compute. Model Apache-2.0, data internally authored synthetic, release pending. New dev shares some mechanism families with training/history; no corpus-wide dedup or independent human ratings.

| Arm | prefix | Comedy NLL | General NLL | strict comedy | general correctness | fragment marker |
|---|---|---:|---:|---:|---:|---:|
"""
for k,m in metrics.items():
 report+=f"| {k[:-2]} | {k[-1]} | {m['comedy_nll']:.4f} | {m['general_nll']:.4f} | 0/8 | 4/4 | {m['training_fragment_marker']}/8 |\n"
report+="""
NLL is teacher-forced completion-token mean averaged over items; does not represent subjective preference. All 48 comedy responses failed strict nonblind researcher review, all 24 generic responses correct. The tagged trained model with tag at inference repeats the training phrase about renaming a meeting place to a conference room in a surprise birthday scene. Both trained arms reproduce irrelevant training fragments. Marker count uses four exploratory strings (会議室に改名, 食材も, 永遠に出られない, 待ち合わせ場所), post hoc, not validated memorization metric. Mode tag alone insufficient; no comparison against full canonical Skill, no independent judge/human/audience/Voice, no individualization or intervention. Stage controller tests 5/5 with trusted metadata only. No actual stage safety detection. Latest main 12 docs and 2 issues unchanged, feedback directory no Dec18 report. Preserve default duo, partner start and tsukkomi, one beat per turn, stop and genuine danger exception. Skill Tree candidate only, record authorized new feedback immediately, protected scripts and canonical Skill unchanged. Site source verified at products/anicca-products/apps/landing/app/research/page.tsx, publish OFF.
Next: increase variety of licensed original training data across mechanisms, distinguish memorization from semantic generalization using domain-family disjoint dev and independently sealed holdout, and use human-calibrated evaluation before DPO. Consider task-conditioned self-distillation rather than single-target replay; this experiment does not reproduce TASR.
References: https://arxiv.org/abs/2612.21572 (2026-12-14 task-aware self-replay preprint); https://arxiv.org/abs/2603.04964 (generic pretraining replay, distinct from this pilot); https://huggingface.co/mlx-community/Qwen2.5-1.5B-Instruct-4bit ; https://github.com/CyberAgentAILab/oogiri-dataset-builder (MIT code excludes data); https://arxiv.org/abs/2512.21494 (human-rated recognition); no external corpus ingested.
"""
(p/"report.md").write_text(report)
prev=pathlib.Path.home()/"comedy-cycle-20261220-2055-replay"
tree=(prev/"tree.md").read_text()+"""
## 2026-12-20 21:55 — Candidate S4 task-conditioned mixed-objective learning
Status: NOT PROMOTED. Applies only in authorized fictional generation or offline model training, never to infer permission or danger from a tag. Dependencies S0 stage/safety, S1 character grounding, S2/S3 causal role behavior, S4 reproducibility. Procedure: retain role-specific instruction, add explicit mode only after authorization, train tagged vs untagged with same comedy coefficient, replay weight, examples and optimizer steps; cross tag/no tag at inference; compare base; preserve all raw outputs, audit generic correctness and transfer failures, evaluate fixed gates and sealed holdout before promotion. Counterexample: AI leaks a meeting-room answer into a surprise birthday scene or says ではでは rather than a new consequence. Evidence: comedy/research/2026-12-20-2155-task.md, 64 actual updates, 72 generations, 0/8 strict comedy per arm, 4/4 general per arm; no role capability gain. Tag does not substitute for scene grounding; do not route production based on it. Next diversify task families, use independent holdout, human preference and audio. New rehearsal/chat evidence recorded immediately when authorized; no raw private transcript or invented audience response. No canonical Skill or protected script change.
"""
(p/"tree.md").write_text(tree)
(p/"DATA-MODEL-CARD.md").write_text("Internal research only. Base: MLX Qwen2.5-1.5B-Instruct-4bit, Apache-2.0, fixed revision and all file hashes in manifest. Two locally saved rank-8 LoRA adapters, see training logs and SHA. Data: 16 reused original fictional/generic training items, 12 newly authored dev examples; no personal data, protected scripts, scraped content, independent holdout or human gold. No claim of commercial/public clearance for data or adapters; release OFF. Reproduction: supply verified model files in model/, run experiment.py using mlx-lm 0.29.1; then summarize.py. No model weights uploaded. Nonblind review, no production or live evaluation.\n")
print(report)
