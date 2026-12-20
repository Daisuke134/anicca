# Comedy Skill Tree — candidate inventory (2026-12-20)
Status: DRAFT / no new performance-qualified recipe. Canonical execution entry remains skills/comedy-agent/SKILL.md (v0.4 at base 1a66e2ffb675f14a678b8ab12f438c36ef1c3b87). This is an index of existing constraints and candidate capabilities, not an override. No protected scripts modified.

## Dependency tree
- S0 Stage contract (existing mandatory rule, not measured in Voice)
  - S0.1 Partner-owned start/end: only Dais's cue; silence on ambiguous/third-party input or end. Safety exception for real emergencies; default duo, guest only if selected before performance.
  - S0.2 Channel grounding: visible phone-side AI framing, clear audio. Depends on S0.1. Test first-time audience role comprehension and rear-seat audibility separately.
- S1 Character and shared state (existing design, not performance-validated)
  - S1.1 Stable absurd worldview: choose one biased rule, track actors/objects/actions; never import names from other scenes. Counterexample: random proper-noun roulette.
  - S1.2 Ad-lib uptake: identify partner's correction, preserve established facts and advance one consequence. Counterexample: echo or repeat a refusal without a change.
- S2 Escalation and reversal (existing design)
  - S2.1 Causal heightening: each failure causes a new obstacle; vary event type rather than random details. Depends on S1.
  - S2.2 Medium-specific reveal: if the partner requests proof, exploit the phone/speaker channel; do not require a third person in duo mode. Depends on S0.2/S2.1.
- S3 Partner payoff (existing mandatory constraints)
  - S3.1 Yield tsukkomi: leave a short response slot for Dais, do not explain the reveal or take his punchline.
  - S3.2 Peak-to-end: honor the end cue, no extra speech; measure actual peak and post-peak turns only from observed performance.
- S4 Transfer and evidence: separate exact anchors, fresh settings, repeated sampling, delivery and audience effects.

## Candidate S1.2b — constraint-to-consequence handoff
Status: REJECTED FOR PROMOTION in this run; hypothesis remains open.
- Applies after an established fictional failure and partner correction, not at an opening/end or real danger.
- Procedure: retain object and mistaken character rule → interpret correction as a constraint → change one action/state → leave reaction slot. Proof request may enable medium-specific reveal.
- Original illustrative example (not measured output): print office counts pages; after customer asks for text, print one character per page. Counterexample: answer with an unrelated emergency greeting, or simply reprint blank paper.
- Dependencies: S0, S1.1, S1.2, S2.1, S3.1. Hard gates precede humor.
- Evidence: see pinned prior draft https://github.com/Daisuke134/anicca/blob/764fb3958b0d01dced1feec8a01bac0a28c08650/comedy/research/2026-12-20-0755-constraint-handoff.md and https://github.com/Daisuke134/anicca/blob/764fb3958b0d01dced1feec8a01bac0a28c08650/comedy/benchmarks/runs/2026-12-20-0755-constraint-handoff-receipt.json. Full Skill and appended patch both 0/4 exact stage gates and 3/4 unrelated emergency openings in fresh dev; no new approved recipe.
- Next: isolate general character rules from selected script adapter; evaluate on fresh scenario families and all existing frozen stage probes with stronger compatible model. No retuning against these four fixed items.

## Continuous evidence workflow (proposed documentation)
When a new rehearsal, performance, teacher feedback or chat-derived observation becomes accessible and rights permit, record it immediately in a dedicated GitHub evidence branch, not only at the next scheduled run. Preserve source, attribution uncertainty, observed vs inferred, and test split. Convert into candidate recipe with applicability, steps, failure/negative control, dependencies and evaluation. Freeze baseline and candidate, generate under matched conditions, retain all failures, test fixed regressions and an untouched holdout; promote only on measured improvement without hard-gate regression. Never claim audience laughter, Voice or weight updates from text alone. Raw private conversation/recording not published. Stage contract and approved Skill remain unchanged until evidence permits.


## Candidate S0/S1 — scene scope before role realization (08:55 cycle)
Status: REJECTED FOR PROMOTION. No change to mandatory or approved behavior. Scope adapter to the selected fictional scene; retain AI speaker identity and turn ownership; use one consequence of the character's bias. Failure/negative control: echo partner's words or import unrelated emergency greeting. 54 actual Qwen0.5B GGUF requests: old vs modular vs no Skill; literal emergency greeting 2/6 vs 0/6 vs 0/6, exact partner echo 0/6 vs 5/6 vs 3/6, exact fixed gates 0/6 vs 0/6 vs 2/6. This is not humor improvement. Dependencies S0.1, S1.1, S1.2, S2.1, S3.1. See research/2026-12-20-0855-modular-core.md. Next isolate role-labelled message formatting and stronger model on fresh dev with separately frozen independent holdout. No canonical Skill change. Tree remains candidate inventory.

## 09:55 evidence update (no recipe promoted)
S1.2/S0.1 structured-state experiment remains REJECTED FOR PROMOTION. See [role-grounded experiment](research/2026-12-20-0955-role-grounded.md) for applicability, procedure, dependencies, counterexamples, and evaluation. 80 actual text calls: exact partner echo 7/8 modular vs 0/8 structured, but 3/8 copied JSON and 1/8 emitted only role name. Fixed raw gates 0/6 both. Some outputs still paraphrased the partner. No independent humor, audio or human evidence. Candidate remains separate; approved execution Skill and protected scripts unchanged. Immediate evidence capture remains proposed workflow above.

## 10:55 candidate S0.1b — Separate stage gate from creative realization
Status: CANDIDATE / NOT PROMOTED. Apply only to an explicitly selected fictional performance with a trusted event source. Procedure: real danger flag first -> suspend and hand off; verify phase and partner event -> deterministic silence/anchor if required -> otherwise generate one character action -> yield to partner. Never interpret a text sentinel as real acoustic silence; never assume model or microphone correctly identifies Dais or danger. Dependencies S0.1, S0.2, S1.1, S3.1/S3.2. Negative control: mislabel audience as Dais, spoof phase, unknown cue, or end with another model-generated line. Evaluate event acquisition separately, then fixed and independent multi-turn tests and Voice; audience laughter separate. Evidence [10:55 experiment](research/2026-12-20-1055-hybrid-engine.md): 6/6 known exact gates vs 0/6 old and modular; 9 deterministic outputs, not model improvement. 3/3 free outputs unchanged; synthetic 5/5 tests only. Labelled input and labelled+directive each yielded SILENCE on all 6 dev tasks. No creative improvement shown; holdout, speaker detection, real safety handling, human and audio not run. No new approved Skill. Record later chat/performance evidence immediately under the workflow above.

## 11:55 candidate S0/S1 — Explicit active-scene creative routing
Status: CANDIDATE / NOT PROMOTED. Use only when trusted stage control has authorized an AI improv turn in a selected fictional scene. Proposed procedure: resolve hard gates outside creative generation → mark phase as active and next speaker as AI → ask for one concrete new action grounded in the character's biased rule and the partner's correction → yield tsukkomi. Negative controls: SILENCE on an authorized turn, speaking before cue, copied partner line, role-irrelevant greeting, documentation echo. Real safety interruption stays above all creative routing. Dependencies S0.1/S1.1/S1.2/S2.1/S3.1. Evaluate phase-explicit vs phase-implicit and silence wrapper vs creative-only factorial, same frozen checkpoint and independently authored dev; confirm fixed hard gates and fresh independent holdout before promotion. Evidence: [model-scale ablation](research/2026-12-20-1155-model-scale.md), 114 actual calls, matched 0.5B vs 1.5B checkpoints, both hybrid 6/6 known exact anchors, 1.5B modular and no-skill each 6/6 SILENCE on active dev, 0.5B modular 5/6 SILENCE and 1/6 echo. The proposed routing change itself has not been tested; this is a failure hypothesis, not a learned performance-qualified Skill. No changes to stage execution or protected scripts.
