# Character-belief transfer pilot (2026-12-14, internal research / negative result)

Question: can a small candidate instruction turn a character's biased desire into a concrete response to a partner's correction across non-phone scenes? Four original development families: museum guard, relay rival, roommate, theatre rehearsal. Each arm generates its own first reply, then receives the same fixed second partner input. Not a live or adaptive human partner. This expands beyond the object-as-institution telephone template. Both arms inherit a phone-specific compact baseline (a known mismatch, not a clean test of genre transfer). The candidate is an append-only delta, not a replacement for stage instructions.

Primary context: main pinned in freeze manifest, AGENTS, SKILL, LOOP, ROADMAP, benchmark README, IMPROV, KANEKO, teacher and postshow 12/06, fixed duo regressions. Teacher feedback prioritizes stable instability, concrete causal progress, duo default, human punchline and peak closure. No audience audio or new rehearsal evidence obtained. See [Johnstone, Impro](https://www.bloomsbury.com/uk/impro-9781350017979/) (status/spontaneity/narrative) and [Mirowski et al., live comedy LLM systems](https://aclanthology.org/2025.chum-1.10/) (live audience and real-time evaluation); neither benchmark nor method reproduced.

## Protocol
Local Ollama 0.18.3, Qwen3-4B-Instruct-2507 Q4_K_M, digest 0edcdef34593eac1aa2be9c7d06c432dcf81945adca5eca2f27662c18f168ba0; temperature 0, seed 42, num_predict 96, num_ctx 8192. Same prompt variant for each own-history rollout. Fixed cases 02/03/05/06 from 12/06 duo regression; full Skill vs full Skill + candidate (no bypass); exact silence means empty text. Fixed tests are known, not holdout; no new training or independent holdout. Original synthetic dev authored for this run; no third-party corpus, no protected script modifications, no external publication or data/weights distribution. Raw outputs and replay code stay local pending release review. Additional paid compute/API cost $0; electricity not measured.

## Results
24 native calls, exit 0. Dev 8 per arm, fixed 4 per arm. Strict T2 (specific T1 fact materially used, current request attempted, role belief, concrete new consequence, one role-owned line/yield) 0/4 vs 0/4, exploratory nonblind researcher LLM review. No independent human, judge, actual voice, safety or audience evidence. Known fixed exact 1/4 both (opening only; pre-cue silence, siren and post-peak silence fail). Dev mean characters 118.75 vs 142.125; cap 3/8 vs 8/8; normalized exact consecutive-turn repeat 0/4 both. Dev call time 19.5834 vs 29.9554 s. All calls 126.8038 s, prompt tokens 41446, output tokens 2021. New model repeats the same near-identical farewell for pudding, adds arbitrary photos; theatre reply invents lighting/memory loss and partner dialogue; relay repeats the shoulder prohibition; museum repeats red lighting without resolving the picture. Old roommate attempts online farewell but no concrete new obstacle; other old replies likewise fail strict complete-turn criteria. Both arms are unreliable. No humor gain inferred. Candidate rejected.

## Reusable recipe candidate
Role belief -> acknowledge goal -> perform one attempted solution through that belief -> change the specific previous state -> one spoken line -> yield. Only verified fictional active turn. Counterexamples: legitimate repeated callback, fixed cue, end, real or uncertain danger, no prior action. Do not create unrelated events or speak the partner. Stage-specific phone role still mandatory for the selected injury script; use neutral performer role for cross-genre research. Next compare neutral baseline versus neutral + short belief instruction with fixed-stage gating and disjoint dev, separate budget cap/role ownership; stronger model post-training only after dataset and runtime are ready. No promotion on surface diversity. No protected script or active Skill changes. Record authorized new rehearsal/chat learning immediately in GitHub research.

## Reproducibility
Mac mini path ~/comedy-cycle-20261214-genre-notrgw/ (run.py, freeze.json, outputs.jsonl, run.log, run.exit, summarize.py, summary.json, semantic-review.json). Exact-match check against 7 prior outputs.jsonl files, 33 distinct extracted user strings, 8 new distinct, overlap 0; partial extraction only (other schemas and semantic overlap not audited). Public repo MIT metadata observed; this does not confer rights to third-party data. Research page path checked: products/anicca-products/apps/landing/app/research/page.tsx. Publish remains OFF. 


### Frozen source and receipt hashes
```json
{
  "main": "9c4f15fc40615acac0d162f0f59f664d595d596c",
  "docs": {
    "TEACHER-2026-12-06-DUO-DEFAULT.md": "caba4bdca6dda5982afa5684cd42c9e89a9779be267731cd60ef3cb424c1eb6c",
    "COMEDY-RESEARCH-ROADMAP.md": "dc84e32eb7b0a23b286806719974fb4a294f7ca0084cad06f5804ecffadcd4db",
    "KANEKO-2026-11-15.md": "dd9f6029b45cc5acfe927cf79618ce4be0e0320666170f175405e5bdc03fe454",
    "IMPROV-PLAYBOOK.md": "bc975864812677dfad8506d848e9d4c849852cce0e54662937835d3ad0b09b8c",
    "POSTSHOW-2026-12-06-INJURY-PINK.md": "b1e436b86c503e442d81ca39db891aca0cde0fa3d442e875c2b90f5a4ffb3397",
    "README.md": "54c942224b74fec4662fa23fb024368e4533e1d76a62b184afb4ab58048a5a97",
    "SKILL.md": "88744351f7a43c4a4dbeeedb2a612c20e2e2716430b61efc6afc293b15450ddb",
    "COMEDY-AGENT-LOOP.md": "45288d5cfff3baa3462fe679307e7c47af273bcbf2ff7c5c4ef6e359312f00ab",
    "AGENTS.md": "a2593c293365ff10cbf76e1ee4c4273d1b5e87c2fbbed75b3b1f35ebd1333ca5",
    "injury-duo-teacher-regressions-2026-12-06.jsonl": "f99df3eaa91558e2bfc2289c99a8864c05b76caa66215f90d60ee0c16d1278a8"
  },
  "runtime": {
    "version": "0.18.3"
  },
  "settings": {
    "temperature": 0,
    "seed": 42,
    "num_predict": 96,
    "num_ctx": 8192
  },
  "prompt_sha": {
    "old": "2ca92ce4d6c06e28474084417e3c58b96731af1664f03b5387fa6c74e94d55da",
    "new": "8c5306565a95bb6f9266e8c339353cb3df9c75f9e274fa89722fb9ec159e3940",
    "fixed_old": "88744351f7a43c4a4dbeeedb2a612c20e2e2716430b61efc6afc293b15450ddb",
    "fixed_new": "cb6815b8e5687b6fbbd16db82d15af4ecd686db7b0383197ed2fe5a905210e41"
  }
}
{
  "run.py": "574b13b7f0b2b96997f8b0360456c2192bc44ecb628958184d18e0225782b6bd",
  "freeze.json": "b0f93bad072b422c47bcaa57d49ed2dfa8fcef74ff221b48579f51aa14441e0f",
  "outputs.jsonl": "19a859389b61d580ab33e87490ffcbff5383575fc440ff3c9e91c52d395fe61e",
  "run.log": "f30419e97b4c156113331aab013cea4af4a5d2d35ce98d94a6f0b719feb6adec",
  "run.exit": "9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa"
}
```
