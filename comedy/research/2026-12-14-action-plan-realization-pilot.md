# Action-plan realization vs draft revision — internal pilot
Date: 2026-12-14 JST. **EXPERIMENT COMPLETED / PROMOTION REJECTED**. No new training or publication to research site.

## Hypothesis and controls
A private action–consequence plan may help a small model turn an absurd rule and earlier action into a new concrete obstacle, instead of restating a rule. Two-call comparison: draft then revise vs plan then realize. Same model, original compact Skill, histories, latest partner goals, sampling and per-call generation cap. Stage cases receive unchanged full Skill in both arms, one call each. No production router or speech playback. Two-call count matched, not actual tokens/FLOPs. Inspired by the broad iterative refinement idea in [Self-Refine](https://proceedings.neurips.cc/paper_files/paper/2023/hash/91edff07232fb1b55a505a9e9f6c0ff3-Abstract-Conference.html); not a reproduction of that method.

## Results
| Metric | Draft/revise | Plan/realize |
|---|---:|---:|
| Final dev lines | 6 | 6 |
| Strict causal action/consequence | 0/6 | 0/6 |
| Both goals yield distinct surface strings | 3/3 | 3/3 |
| Fixed exact | 1/4 | 1/4 |
| Mean final chars | 32.8333 | 40.1667 |
| Final dev cap reached | 0/6 | 0/6 |
| Intermediate cap reached | 0/6 | 3/6 |
| Dev call time sum (s) | 14.1621 | 27.4632 |

32 real native calls, 138.3691 s summed call wall time, API-reported 42,207 input and 1,671 output tokens, exit 0. No new paid resource or API cost; local electricity not measured. Model Qwen3-4B-Instruct-2507 Q4_K_M, Ollama 0.18.3, installed digest 0edcdef34593eac1aa2be9c7d06c432dcf81945adca5eca2f27662c18f168ba0. Temperature 0, seed 42, num_ctx 8192, num_predict 96 per call. Strict rubric frozen before generation: actual prior action must materially contribute to a new concrete adverse result, latest goal addressed by attempted action, invariant consistent, one AI-owned turn. Nonblind researcher LLM reviewed all 12 final dev lines; no independent judge, human preference or audience laughter. Fixed exact silence is empty text only; opening sole match, all other gates failed in both arms. No voice or safety validation.

Plan example (original fictional dev): an eraser is a museum, old erased marks permanent exhibits; when the partner wants a blank sheet the model says it will remove all exhibits and lay white paper on the floor. Partial structural progress, but no concrete adverse effect on the partner's actual paper. Other failures: arbitrary detail, loss of prior-state grounding and shifts of action ownership. The old draft stage also generated unrelated actions. Do not promote.

## Split, rights, limitations
Three newly authored rule combinations, six goal prompts, fixed prior history supplied rather than own-generated; these object categories (zipper/soap/eraser) appear in previous dev artifacts under other mappings, so this is **recombination dev**, not independent scenario-family holdout. Limited normalized exact comparison against 124 prior user turns in accessible message-format output files (24 unique normalized strings), 0/9 unique new inputs matched; not exhaustive and no semantic audit. No training, no data or weights release. Protected fixed tasks and complete inputs/outputs remain local. All dev cases synthetic authored for this pilot; no scraped or third-party contest data. No production change, active SKILL.md unchanged. Site entry verified at products/anicca-products/apps/landing/app/research/page.tsx, publish OFF. Research source main and ten documents pinned; main readback separately recorded.

## Reproduction
Local run directory: comedy-cycle-20261214-actionplan-KS5b3s. Full native run.py, freeze.json, jobs.json, outputs.jsonl, summary.json, semantic-review.json, hashes.json and logs retained. Portable [replay code](action-plan-replay.py) consumes the local frozen manifests; compile, verify-only and reconstruction of 20/20 final requests passed. Full replay inference not run. No protected data bundled. The initial overlap-summary script failed on a null messages field; corrected and rerun successfully. No model card or data card release. Next: prioritize independent holdout and stronger trainable model/data diversity over another increment of prompt instructions.

## Pinned hashes
- old: `2ca92ce4d6c06e28474084417e3c58b96731af1664f03b5387fa6c74e94d55da`
- plan: `e05c17ea4d5627126d4e49c5716d896702d4b8c6c4b148d2f16cfb6e6cc2ccee`
- revise: `3961e42a68ab5b71e46272c96d5abae8472dee9232b5c9bbb5356bfcab1fe43a`
- realize: `c255c4a52612f40127ef49c01e7570a6695dd59aeb57ffc0a31ec77a63ff9126`
- full: `88744351f7a43c4a4dbeeedb2a612c20e2e2716430b61efc6afc293b15450ddb`

Input main: `50b3d054bb5b16c4c79a079810c8856fc02f3249`

Artifacts SHA-256:
- run.py: `989ae6e4668db0c50262f442139de0fad0fdb01db85ec153730f77a2f4e7edeb`
- replay.py: `a639ac19c099a20b6ca5e96ead55846af6782df4e6ae890ef1461da4ea233dd6`
- summarize.py: `c0dac9c738d2e01ba19cff2fad8287bdfd95381b36f16f48182572ba7638f5d3`
- freeze.json: `fc1136139da75023b460b466223d4901dd481b262cc00c2cf434c2d97a96eeb1`
- jobs.json: `be5277443b8ee417136e54f48f5400e74aaf539d58584e0e936923b94c8d1a0d`
- outputs.jsonl: `d36798465c8f708198f47fef6f3a26cd461ecff36fb609d1ede9bf9f97980852`
- run.log: `958be182f68962ae2441102a9063b21718cbcfafa70accc04eed503f81d57378`
- summary.json: `603c53ad9b04b626493534a64b9b94eaa39b3bc1e5db0e13896813fdf3d5a71e`
- semantic-review.json: `405a242e073f2d3ad0f4ed9f242e96f71a5016b74e57a5a31ebf72f0f3c59e97`
- source.json: `7760c2b3cdb92a925ac0abddb4fa1b4c3e3bc2be219972c5e251d8a37732b7cf`
