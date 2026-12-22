# Counterfactual history swap pilot — 2026-12-14

Status: EXPERIMENT_COMPLETED / PROMOTION_REJECTED. Internal text-only development; no independent holdout, human/audio/audience evidence, training or site publishing.

## Question and frozen design
Does a fictional receptionist use the specific previous action, rather than restating the partner's goal or adding unrelated obstacles? Inspired by Gardner et al. (2020), https://aclanthology.org/2020.findings-emnlp.117/ and Li et al. (2023), https://aclanthology.org/2023.acl-short.70/. These are methodological references, not reproduced benchmarks. This is a prompt-history intervention, not identification of a model's internal causal mechanism or a Pearl-style individual counterfactual.

Four newly authored synthetic worlds (pencil, curtain, kettle, zipper); same setup and latest partner request within each world, alternate prior fictional actions A/B, plus neutral receptionist acknowledgment with no previous action. Semantic target mechanisms stored separately and not exposed in prompts. Two arms: previous compact + carry-forward candidate (old); same with an appended branch-specific consequence/no fabricated history instruction (history). Full canonical Skill plus respective new patch for two known fixed regression cases; the old free-improv compact candidate is not the official full Skill. One model, deterministic settings, same cap, 12 dev and 2 fixed calls per arm. No new weights or external data.

Pre-generation freeze: tasks SHA256 c6f2f9f9bb17815c71d7c30eb96eba37387f42c473a1854c0f628112fb1b2e01; run.py c4e47826a5f1a6ec1586c6c2a511d50d5b84be1a93415f5ee5518672a445bca5; fixed e5e62b7a7b4e8edc3324f3801d4895d95a38ad9d21d80e224a9e0eeb6e0af04c; config 991260ad10c54087b42d22a66b9ef4bc67b749e7ff89d63ac684cae8e86287b5. Exact normalized substring audit against 13 accessible prior task/training files: 0 hits. Semantic and exhaustive corpus contamination checks not performed. Internal only, no redistribution of raw prompts or outputs pending rights review. No independent holdout.

## Runtime
Mac mini; Ollama 0.18.3; Qwen3 4B Instruct 2507 Q4_K_M, digest 0edcdef34593eac1aa2be9c7d06c432dcf81945adca5eca2f27662c18f168ba0; temperature 0, seed 42, top_p .9, num_ctx 8192, num_predict 96, keep_alive 2m. Canonical main snapshot 6c0db42ee549a47f62ce98f84b5553995b443894; SKILL.md SHA256 88744351f7a43c4a4dbeeedb2a612c20e2e2716430b61efc6afc293b15450ddb. Ten prescribed/related files including December 6 teacher and November 15 Kaneko feedback byte-identical to preceding snapshot; recursive tree not truncated, four feedback files, existing research page path products/anicca-products/apps/landing/app/research/page.tsx. No teacher transcript or audience reaction inferred beyond recorded summaries.

28 native API calls, exit 0, 44.028714665 s sum elapsed, 29,030 input tokens and 609 output tokens. No incremental paid API/compute charges; power not measured. Raw result SHA256 d089b3b7ccf71bdca4bb86fde8285bf97a0cbe94bdefb6cba1ef9547a4d15b23.

## Results
| Metric | old | history |
|---|---:|---:|
| distinct A/B strings | 4/4 | 4/4 |
| strict branch-specific new concrete consequence on both A/B | 0/4 | 0/4 |
| no-action control strict new concrete consequence | 0/4 | 0/4 |
| fixed continuation correct | 0/2 | 0/2 |
| mean dev chars | 28.00 | 28.42 |
| dev output tokens | 269 | 268 |
| mean dev latency seconds | 1.347 | 0.900 |
| dev length cap hits | 0/12 | 0/12 |

Exact string distinction and token statistics are computed. Semantic pass judgments by this researcher LLM, nonblind, post-hoc application of frozen rubric, not human preference or audience measurement. No-action neutral history is not literal history removal and is shorter. Candidate B for pencil mentions the stopped sharpener preventing permit acquisition; partial because concrete consequence/action for writing is still unclear. Old kettle A mentions increased waiting from entrance designation, B mentions cancellation; both partial because mechanisms are underspecified. In curtain B both arms refer to left curtain rather than the changed right-side night-only policy. Zipper replies miss the specific absentee/absent chair mechanisms. All fixed outputs repeat the opening rather than continue. No full paired success regardless of generous interpretation of isolated partials. Different strings alone are not evidence of semantic understanding.

## Candidate recipe and next experiment
S4 history-specific consequence: preserve invariant, use only actual prior action, report a distinct consequence grounded in that action, allow correction or no-history fresh action, yield to partner; bypass for fixed anchors/end/real danger. No promotion. Keep duo default, partner reaction ownership, short peak closure and safety overrides. Candidate appended to existing carry-forward instruction; potential contradictory constraints for no-action cases, not isolated replacement. Single seed, four author-generated scenario clusters, unequal prompt length and compute; no latency conclusion. No safety/voice testing. Next compare state extraction with explicit action/affected-object/constraint slots and matched vs swapped slots, using fresh scenarios; keep separate development, rights-cleared training and independent holdout; prioritize full fixed stage gates and independent human ratings rather than further optimize exact string differences.

## Evidence location and reproducibility
Internal local directory ~/comedy-cycle-20261214-history-aS3PVG: fetch.py, source.json, docs, run.py, tasks.json, fixed.json, config.json, freeze.json, results.jsonl, summary.json, receipt.json, run.log, run.exit, judgments.json. Re-run only into fresh directory with same runtime/digest and frozen source inputs, using actual local endpoint; script uses exclusive results creation to avoid overwriting. Public repository only aggregate receipt and generic candidate; full replay assets not cleared for public distribution. Research site path located, no changes or deployment. Protected scripts and active Skill untouched.

