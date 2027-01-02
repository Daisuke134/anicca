# Causal Comedy World State Planner — 2026-12-24
CANDIDATE / NO PROMOTION. Development-only executable symbolic candidate selection + surface realization, not an LLM or learned humor model. 
## Question
Can an explicit prior world state and current partner correction prevent choosing an already impossible action while keeping the response directed to the correction? Read main SKILL blob 2241937f20c334db8f95f79a0e1c80dc5817742f, AGENTS, loop, roadmap, bench README, playbook, self-improving humor, AI-native catalog, KANEKO, teacher Dec 6 and review Dec 20, issues #10153/#10150. The existing Skill Tree is absent on main (404), retained in draft #10336.
## Method
Six original Japanese fictional scenarios, 2 corrections each, 5 shared action fragments per scene. Four deterministic policies with same candidate bank and stable action ID tie-break: prior-only, state-only, correction-only, state+correction. State is manually supplied, not extracted; correction target is manually supplied, not predicted. No human or third-party data. Code executed as JS twice, exact JSON equality; reversed bank order checked in every case. Reproduce: node run.mjs. No paid compute or production changes.
## Results
- prior_only: n=12; feasible 0; correction tag 6; both 0; order invariant 12; mean codepoints 13.50
- state_only: n=12; feasible 12; correction tag 6; both 6; order invariant 12; mean codepoints 18.00
- correction_only: n=12; feasible 1; correction tag 12; both 1; order invariant 12; mean codepoints 14.92
- state_and_correction: n=12; feasible 12; correction tag 12; both 12; order invariant 12; mean codepoints 19.17
## Limitations and failures
The same hand-authored preconditions and tags used to select candidates are used to assess them; the apparent gain is by construction, not independent evidence of meaning or humor. Six settings were written alongside the algorithm; no true holdout, no fixed-stage full Skill regression, no independent LLM outputs. Corrections and state are oracle inputs. A tag-matching candidate can still be weak: AI plant guide's photo/entrance response may be too predictable; AI archive's photo of a seal does not fulfill the original request; AI calendar's 30-minute double-accounting can sound like an ordinary accounting trick. Candidate generation itself is hand-banked; novel surface fragments are not learned. No actual partner reaction, audience laughter, teacher/human/judge scores, SFT/DPO, or voice. Do not use these as preference labels.
## Candidate recipe
S1/S2/S3/S4: keep the human's goal, biased character objective and prior world facts in a compact state; use the actual correction to propose 1 concrete consequence compatible with those facts; do not force mechanism changes or explain the gag. Leave human the reaction and punchline; stop on explicit end. Stage contract (human-led opening, exact anchor, selected cast, safe exception) overrides; no planner deployment. For promotion require independent generation from full frozen skill old/new with separately authored novel scenarios and state annotations, fixed regression, independent blinded human ratings >=20 holdout and actual audio/laughter separately. Record new authorized feedback immediately as candidate evidence.
## References and rights
Google Research, Shaping the Narrative Arc (2020): https://research.google/pubs/shaping-the-narrative-arc-information-theoretic-collaborative-dialogue/
Live performance review: https://aclanthology.org/2025.chum-1.10/
Oogiri builder MIT applies to code only, not source data: https://github.com/CyberAgentAILab/oogiri-dataset-builder
AAAI six axes: https://ojs.aaai.org/index.php/AAAI/article/view/40567 ; HumorBench expert audio: https://humorous.dev/reports/humorbench
Existing article schema checked main products/anicca-products/apps/landing/data/research/comedybench-first-slice-2026-12-06-en.json. Internal draft only, publish OFF; no third-party material collected, no claimed public license for generated fixture pending review. 
## Runtime blockers
Desktop Commander online but monthly calls paused; Reason Primary device list empty; local torch present, transformers/llama_cpp absent, GitHub DNS failed; GitHub connector works. No open-weight generation/training. No protected script or active Skill edits.
