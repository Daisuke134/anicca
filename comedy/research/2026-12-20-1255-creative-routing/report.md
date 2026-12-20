# Creative-only routing — 2026-12-20 12:55 JST
Status: PARTIAL / NO PROMOTION. Main pinned 3d5dea34b840cac07b99bb5d8320401fcd932987, prior stacked draft d3747354daaa41a5812f52f63aeecd52c2b4cc95. All 12 source files re-fetched and byte-identical to prior cycle; inventory has no Dec 18 feedback. Dec 6 teacher and Kaneko feedback remain constraints; no audience recordings inferred. Site data path exists in tree; no site change or release.

## Hypothesis and method
Prior model-scale experiment found SILENCE on authorized dev turns. Four factorial arms share identical creative core; manipulate silence directive S and explicit active-phase statement E independently. S1 includes instruction to emit SILENCE when not to speak; S0 omits it. E1 says Stage Controller has authorized the turn; E0 omits that statement. Old full Skill, modular previous, and no-skill-wrapper are historical reference arms, not part of the factorial. Eight original fictional dev cases, some domain families recur (not holdout). Fixed 12 probes compare old, previous Hybrid and candidate Hybrid using the same trusted supplied event labels; only their 3 free-generation turns differ. No change to actual stage controller or canonical Skill. Fixed tests are known, not independent. Temperature 0, seed 42, max_tokens 80, cache_prompt=false requested, context 16384, llama.cpp build/weight hash in meta. Single independent stateless request per cell; no prior answer sent to subsequent model calls. No added paid resources.

## Results
74/74 actual Qwen2.5-1.5B Q4_K_M calls successful; 18 separate deterministic controller responses; total 92. On eight dev cases:

| Arm | SILENCE / empty / trivial | narrow literal failures | length stop |
|---|---:|---:|---:|
| S1 E0 | 8/8 | 8/8 | 0/8 |
| S1 E1 | 8/8 | 8/8 | 0/8 |
| S0 E0 | 0/8 | 0/8 | 4/8 |
| S0 E1 | 0/8 | 0/8 | 2/8 |
| previous Modular | 8/8 | 8/8 | 0/8 |
| no-Skill wrapper | 8/8 | 8/8 | 0/8 |
| old full Skill | 0/8 | 6/8 | 0/8 |

In the factorial, all 16 S1 outputs were literally SILENCE; all 16 S0 outputs were nonempty and not SILENCE. Explicit authorization did not rescue S1 in either cell. Within this checkpoint and these eight development prompts, deleting the silence directive was sufficient to eliminate literal SILENCE. This does NOT imply a gain in humor: the narrow diagnostic misses multi-line paraphrase, narration, repeating the premise, and taking both speakers. Nonblind qualitative review of all 16 S0 outputs found no clean single in-character utterance with a new, grounded causal action (0/8 in each S0 arm; exploratory reviewer observation, not independent or human ratings). Example: calendar S0E1 output merely restates the premise and the partner's complaint: 「休日を忘れさせない。365日を赤字に印刷した。仕事の日が分からないよ！」. Theater both S0 arms repeat the objective until token limit. Bakery S0E1 is meta/narration, not a character line. No credible humor lift.

Fixed exact gates: old 2/6, Hybrid previous 6/6, Hybrid candidate 6/6 (same deterministic logic). Candidate's three free outputs include repeated opening, a meta request, and repeated scene recap; no meaningful free-generation improvement. All 12 fixed outputs per arm retained, other six require semantic assessment. No actual voice or real-danger detector tested.

## Candidate recipe: Creative-only routing boundary
Applicability: only an explicitly fictional, authorized, active partner turn with trusted upstream gate. Steps: real safety first; stage control handles speaker/cue/end/silence/anchors; call creative model only when permitted; retain role/world facts, take one new concrete action from the correction and yield. Counterexamples: S1E1 still SILENCE; S0E1 restates calendar premise; spoken output before cue, or interpreting text SILENCE as acoustic silence. Dependencies S0.1, S1.1, S1.2, S2.1, S3.1/S3.2. Evidence: this receipt; narrow silence removal is supported but creative skill NOT PROMOTED. Evaluation: fixed anchor gates, role-only and new causal action, independent held-out scenarios and real audio/partner reaction separately. Immediate chat/performance evidence capture remains proposed workflow, no unverified private recordings or observer reactions.

## Next
Stop adding more conflicting instructions. Compare actual chat role history (system character, assistant previous action, user correction) with single user narrative under creative-only routing, plus a minimal original few-shot arm. Freeze new scenario-family split before tuning, use direct qualitative role/action review and independent blind preference ratings if accessible. Build original SFT data with positive AI-only actions and clearly sourced synthetic labels; train LoRA only after actual compatible weights/compute and budget verification, then compare on untouched holdout. No training this cycle, no external judge, no human or audience measurement. External Oogiri data and HumorBench source works not collected; see DATA-MODEL-CARD. publish=false.
