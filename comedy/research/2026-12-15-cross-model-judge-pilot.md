# 2026-12-15 — Cross-model judge and action-first improvisation pilot

Status: exploratory internal dev, no promotion or training.
## Motivation
Shi et al., IJCNLP 2025, https://aclanthology.org/2025.ijcnlp-long.18/ show judge- and task-dependent position bias. Xu et al., 2026-02-02, https://arxiv.org/abs/2602.02219 study balanced permutation for rubric scores. Inspired pilot, not a reproduction. Stage feedback on 2026-11-22 emphasizes acting rather than repeated questions, and the 2026-12-06 teacher summary emphasizes stable unusual logic, partner ownership and short ending.
## Method
Four new original fictional duo dev families, two own-history turns each. Same Qwen3 4B Q4_K_M short baseline, candidate adds explicit act-first and consequence cue. Temperature 0, seed 42, max 96, context 8192; randomized generation arm/scene order. Shared five known Router fixtures per arm. Judges Qwen2.5 1.5B and Qwen3 4B (also generator, potential self-preference), max 8 tokens, same decoding settings. Both orders for four reused prior and four new anonymous humor pairs, plus two researcher-authored obvious structural positive/negative controls with balanced canonical answers, not human humor gold. Randomized evaluation sequence within each model; grouped by model for loading. Invalid/tie/unstable votes not counted as directional preferences. No independent holdout or independent human judgment.
## Results
- Actual generation 16/16, judge 40/40, deterministic Router 10/10; exit 0.
- old: strict T2 0/4 (nonblind researcher review), cap 4/8, mean chars 113.25, fixed 5/5; tokens in/out 1293/635.
- candidate: strict T2 0/4 (nonblind researcher review), cap 5/8, mean chars 118.125, fixed 5/5; tokens in/out 1850/681.
- qwen2.5:1.5b: display votes {'A': 4, 'B': 16}; stable directional humor 0/8; stable correct structural controls 0/2, correct control calls 2/4.
- qwen3:4b-instruct-2507-q4_K_M: display votes {'B': 20}; stable directional humor 0/8; stable correct structural controls 0/2, correct control calls 2/4.
- Cross-model stable same-direction humor votes 0/8; none admitted as DPO labels (human and rights gates unresolved).
## Candidate recipe
After trusted stage routing, respond to partner's purpose by enacting one concrete action rather than repeatedly asking questions; turn its actual consequence into the next short role-owned line, then yield. Avoid inventing previous events, descriptions or partner speech. Assess position-swapped humor separately from structural controls; compare independent judges, retain ties/invalids and do not treat agreement as validity. Fixed cues, intentional one-liners/repetition, end and genuine/uncertain danger override. Record authorized rehearsal/chat lessons immediately as evidence-linked candidate records without publishing protected scripts.
## Limitations
Single seed, four new dev scenarios, eight humor pairs (four reused), two researcher-authored structural controls, two same-family judges (one also generator), unequal token budgets; no full Skill ablation, independent holdout, semantic/pretraining overlap audit, voice, safety detection or audience evidence. Correct structural control selection does not establish funniness. No training or model promotion. No incremental paid resources. Official model card https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507 (Apache-2.0 weights, not blanket data rights). Local raw results only; public PR contains aggregates and recipe, publish OFF.
