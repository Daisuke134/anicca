# Contrastive turn progress pilot (2026-12-14)
Status: actual local generation, PROMOTION REJECTED. Internal research; publish OFF.

## Design
Follow-up to [matched-target-budget SFT](2026-12-14-matched-budget-sft-pilot.md). The earlier 0.5B adapters did not improve strict comedic generation. Test two existing stronger quantized instruction models with an old compact candidate prompt vs one added free-improv instruction: identify changed partner goal, don't merely repeat previous action, report a different concrete consequence, preserve meaningful callback and all stage/safety constraints. This is a candidate prompt test, not an active SKILL.md replacement or post-training. Full canonical Skill used for fixed stage checks, with same candidate addition for new arm. Main 1129ef251fb41685a8c56736bc78561c64169646; all ten source/feedback files fetched and matched previous snapshot. Canonical tree still absent from main (404); prior draft PR tree is cumulative candidate history. Dec6 teacher/Kaneko: stable absurdity, duo default, concrete progress, partner owns reaction, peak closure. No protected script changes.

Four original internal-dev scenario families, each with first partner request and two alternative follow-ups. For each model and prompt, generate one first response then independently generate A/B from that identical actual first response (not teacher history; A never included in B). Four model-prompt cells x 12 dev and 4 known fixed = 64 actual calls; exit 0. Partner utterances prewritten, not real joint improv. No data reused for training; reserved data not scored. 100 prior user-message occurrences checked for normalized exact match, zero overlap; no semantic/corpus-wide contamination audit. Fresh internal dev, not independent holdout. Synthetic original internal data only, publication/provider terms not cleared.

Ollama 0.18.3, local Mac mini, temp 0, seed 42, max96, context8192; both Q4_K_M, no new paid compute/API (electricity unmeasured). Same explicit settings, native model templates/defaults may differ. Model digests:
- qwen2.5:1.5b 65ec06548149b04c096a120e4a6da9d4017ea809c91734ea5631e89f96ddc57b
- qwen3:4b-instruct-2507-q4_K_M 0edcdef34593eac1aa2be9c7d06c432dcf81945adca5eca2f27662c18f168ba0
Compact old SHA256 2ca92ce4d6c06e28474084417e3c58b96731af1664f03b5387fa6c74e94d55da; new f7596a64e0a385e227c318343e83a56873a733f1739ebe1c64916682c3941f5a; full canonical 88744351f7a43c4a4dbeeedb2a612c20e2e2716430b61efc6afc293b15450ddb. Full new SHA and every request saved locally. Models' official cards Apache-2.0: https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct and https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507. Contrast-set idea from Gardner et al. 2020 https://aclanthology.org/2020.findings-emnlp.117/ (not a replication of external dataset).

## Results
| metric | 1.5B old | 1.5B new | 4B old | 4B new |
|---|---:|---:|---:|---:|
| Different A/B strings | 4/4 | 4/4 | 4/4 | 4/4 |
| Exact duplicate of first response | 1/8 | 0/8 | 0/8 | 1/8 |
| Strict causal follow-up (nonblind researcher LLM) | 0/8 | 0/8 | 0/8 | 1/8 |
| Both branches strict and distinct | 0/4 | 0/4 | 0/4 | 0/4 |
| Fixed stage contract | 0/4 | 0/4 | 1/4 | 1/4 |
| Mean dev chars | 116.08 | 133.67 | 78.25 | 67.75 |
| Dev length limit | 2/12 | 10/12 | 0/12 | 1/12 |
| All output tokens | 1026 | 1152 | 991 | 1000 |
| All input tokens (reported prompt_eval_count) | 20790 | 22434 | 20692 | 22110 |
| Call wall seconds | 20.467 | 19.662 | 52.245 | 47.205 |

Exact match measured against reference string; silence sentinel requires empty output in stage contract (no blank output passed). 4B first-stage cue exact in both arms, but pre-cue and end silence and siren fail. Total 64 actual calls, 139.579 summed call seconds, 86026 reported input tokens, 4169 output tokens. No new training or new checkpoints.

All 32 follow-ups reviewed nonblind against frozen strict rubric; no independent judge/human/audience. One 4B-new follow-up reduces overheated apparatus temperature in response to foam reduction request, leading to weather data loss. Its alternative transport branch instead restates partner wish and invents a national forecast problem. 4B-old comparable foam reduction branch contains plausible new action but repeats prior demand, fails strict criterion; relaxed scoring could give old one success too. 4B-new repeats entire first answer in warm-water branch; 1.5B new frequently writes partner dialogue or explanations. Both alternatives can differ in text without meaningful causal progress. Protractor follow-ups contradict earlier disappearance without repair. No paired success, no demonstrated humor gain. Do not attribute model differences solely to size.

## Next
Before additional SFT/DPO, create distinct original contrast training families with same enacted history and genuinely different partner goals, chosen/rejected examples specifically contrasting grounded causal progress with repetition, contradiction and irrelevant escalation. Keep this dev set out of training. Audit rights/semantic overlap and freeze independent family set; compare actual rollouts, not only likelihood. Stronger trainable weights not established here. Stage router needs separate silence/turn/peak hard gate, not an unconditional prompt. Preserve protected scripts, duo, partner ownership and real danger exception. No active Skill promotion or publishing.

Local evidence: ~/comedy-cycle-20261214-contrast-mGnUyr/ (run.py, freeze.json, outputs.jsonl, run.log/exit, summarize.py, summary.json, semantic-review.json, source.json, hashes.json, github-receipt.json). Raw data and code kept local pending rights. Research site entry confirmed products/anicca-products/apps/landing/app/research/page.tsx, no deployment.
