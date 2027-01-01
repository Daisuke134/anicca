# Teacher targeted revision vs generic alternative: negative pilot (2026-12-15)

Status: completed local inference; negative gate; no SFT or promotion. This is a new exploratory development experiment, not a reproduction of Self-Refine or independent holdout. Main at freeze and subsequent readback are recorded in the summary; all 11 named source files matched. Skill Tree exists on draft PR, not on the frozen main. The official Skill and selected scripts were not altered. Research site route observed: products/anicca-products/apps/landing/app/research/page.tsx; publication OFF.

Hypothesis: a second call requesting a concrete role-owned causal action improves teacher trajectories compared with a second call asking for an alternative. Same Qwen3-4B-Instruct-2507 Q4_K_M, temperature 0, seed 42, 96-token cap, 8192 context. Four original fictional families (two candidate, two dev), two own-history turns, two arms, two calls per turn: 32 actual calls; identical existing router 5 known fixed cases/arm, no voice. Randomized job order fixed. First draft and final logged; final becomes next history. Same call count, unequal tokens and instruction lengths. Model/source prompt identity and settings in summary. No external datasets used. Teacher candidates quarantined; no training/release clearance for raw generated data.

| Metric | Generic alternative | Targeted revision |
|---|---:|---:|
| Actual calls |16|16|
| Final turns |8|8|
| Strict T2 causal progress |0/4|0/4|
| Final length cap |0/8|2/8|
| Mean final chars |52|67.625|
| Input tokens |2921|3539|
| Output tokens |735|842|
| Call seconds |29.497|28.037|
| Known fixed router exact |5/5|5/5|
| Candidate trajectories accepted |0/2|0/2|

Nonblind researcher LLM structural review: current goal, concrete own action, actual prior event as cause, new playable consequence, own spoken turn. Not independent human preference or humor. Revision umbrella showed partial grounding (prior patch referenced), but no appropriate goal-directed action and premise contradiction; stamp both finals truncated; other families invent irrelevant history or repeat. No promotion. No paid compute added. Timing not controlled for caching/load. No independent holdout, full semantic overlap audit, voice, safety, audience laughter, checkpoint or training. Local run code, freeze, outputs, quarantine, review and hashes retained; raw examples and protected fixtures not uploaded to public repository. No external posting or publication.

Candidate next: original author-edited demonstrations with provenance, independent review, freeze family-separated evaluation before SFT; compare base vs trained and skill on/off; preserve live safety and cue gate.

References: https://proceedings.neurips.cc/paper_files/paper/2023/hash/91edff07232fb1b55a505a9e9f6c0ff3-Abstract-Conference.html (Self-Refine inspiration; not its exact protocol); https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507 (Apache-2.0 base model card; does not by itself establish training/release clearance for all data).
