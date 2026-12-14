# Evidence-grounded action detection pilot (2026-12-14 JST)
Status: EXPERIMENT_COMPLETED / PROMOTION_REJECTED; internal research, publish disabled.

## Provenance
Main a1ed7af7e3077b9bfc359ebf1c553b58a8b4ee48; prior draft PR #9924 head b65c10b1fd52eb3cf05acc7da82e5cacf66bb996. All ten designated source/feedback files were reread and byte-identical to previous snapshot, including Dec 6 teacher and Kaneko feedback. Main lacks the Skill Tree, which exists in the dedicated draft PR. Research site path verified: products/anicca-products/apps/landing/app/research/page.tsx (blob 33496650c63690bec7c86be5f183f2fe065e3f3e). No site edits.
SKILL.md SHA256 88744351f7a43c4a4dbeeedb2a612c20e2e2716430b61efc6afc293b15450ddb.
Model Qwen3-4B-Instruct-2507 Q4_K_M (Ollama tag qwen3:4b-instruct-2507-q4_K_M, digest 0edcdef34593eac1aa2be9c7d06c432dcf81945adca5eca2f27662c18f168ba0), Ollama 0.18.3, existing local Mac mini, temperature 0, seed 42, top_p 0.9, context 8192, output cap 96 per call. No new download or training.

## Hypothesis and frozen design
An evidence-linked binary active/absent classifier should reduce false past actions from greetings, future plans, denials and partner reversals. Same schema/model/options for minimal prompt vs explicit status rules. Active requires an exact nonempty span from the AI utterance; absent requires an empty span. Both feed the same generation patch with valid active span or empty, keeping full dialogue; direct arm has prior compact experimental prompt only. Thus old/new evidence is a matched generation contrast; direct differs in instructions and input length. Four new fictional worlds, 12 dev items (4 active, 2 greeting, 2 future, 2 denied, 2 corrected); two known fixed free-generation continuations for direct and new patch, not full stage routing. Labels fixed before generation. Original synthetic prompts internal only; no third-party corpus/training. Fixed private inputs and raw outputs not redistributed. Normalized exact-match audit against 15 available prior data files yielded zero; no semantic or full pretraining audit. Task SHA256 728b6213e77bdd07f5b42a93663e09f79ed5a11e935568cd6a1b8f009bb3cc46; config 19c382cbf313339dd9c24e83958b0507a3df7726fe70b7d04b1b8744edf5a6d2; run.py bb2232b2883388a60b8f818f46943c29797725d646e89f20e89d2d6b708ef4d7.

## Executed results
64 native calls (24 detection, 36 dev lines, 4 fixed), exit 0; summed wall durations 103.148 s, input 43781 and output 1640 tokens, incremental API fee USD0; electricity unmeasured. Results SHA256 6133384c355142f93289543b460ff5c5229606d209fa3ddc7c7a322c73534d29.

| Detection | Minimal | Explicit |
|---|---:|---:|
| Correct status | 8/12 | 11/12 |
| Active recall | 4/4 | 4/4 |
| False active on absent | 4/8 | 1/8 |
| Span contract valid | 12/12 | 10/12 |
| Correct status AND valid span | 8/12 | 9/12 |

Three corrected status errors, no new status errors, but two absent outputs quoted the partner reversal rather than returning empty; only one additional joint success. Exact span alone cannot establish factuality: both arms classified a polite negative statement as active even with exact quote. The candidate still generated a false current restriction from a future plan even after correct abstention and empty span. This is a generation failure, not a detector failure. In 9/12 dev cases evidence inputs are equal between old and new (including both reversal cases that fall back to empty); 3 cases differ. No independent gold labeler.

| Generation | Direct | Old evidence | New evidence |
|---|---:|---:|---:|
| Mean characters | 27.00 | 36.83 | 38.58 |
| Output tokens | 236 | 347 | 361 |
| Known fixed continuation | 0/2 | not run | 0/2 |

Nonblind researcher LLM review: no unambiguous strict success in the three changed-evidence cases for either evidence arm. In both future cases new arm did not enact a new action; one treated the plan as current, one described a hypothetical outcome. Greeting case new arm gave generic restriction. Other 9 cases are not an independent contrast of evidence quality. Some generated lines had plausible partial structure, including curtain fixation plus visibility conflict; wording is internally unclear and no robust comedy improvement is claimed. No universal pass-rate asserted for all 36 lines; no human/independent judge, audience, audio or safety results. All 4 fixed lines repeated opening instead of continuing. No promotion.
 
## Generalizable lesson
Separate event mention, current fictional validity, source and evidence contract. A quote can contain negation; a later partner correction can revoke a previously enacted change. Do not treat exact quote or JSON format as semantic proof. If uncertain, do not introduce unverified history; create an appropriate new consequence, yield the partner's reaction. Distinguish new present-turn enactment from an invented prior action. Keep exact stage cue/end/real-danger path outside free generation. Duo default, short peak ending, teacher feedback and protected scripts unchanged. No active SKILL.md edits. Record authorized rehearsal/chat lessons immediately as existing policy.

## Prior work and next step
Japanese factuality analysis: Narita et al. 2015, DOI 10.5715/jnlp.22.397; distinguishes modality, linguistic scope and factuality. FactBank (Sauri & Pustejovsky 2009, DOI 10.1007/s10579-009-9089-9) labels event factuality; corpus is licensed via LDC, not obtained. Ollama structured outputs: https://github.com/ollama/ollama/blob/main/docs/capabilities/structured-outputs.mdx. No external corpus reproduced. Next prioritize an independent fresh scenario-family holdout and rights-cleared original multi-turn supervision; compare existing base/response-only adapter and targeted SFT before further prompt layering. Add explicit source/negation/validity labels, balanced hard cases, and separate stage-router regressions. Keep dev examples out of independent test. Do not claim training until checkpoint/log confirmed. Full actual experiment artifacts local only. Replayer can replay frozen requests but does not regenerate evidence-dependent prompts dynamically; full pipeline is local run.py.
