# Matched model-scale ablation: 0.5B vs 1.5B (2026-12-20)

Status PARTIAL. No Skill or model promotion. The hypothesis was that a larger checkpoint may reduce speaker/scene collapse. Same Qwen2.5 Instruct family and Q4_K_M quantization, but distinct trained checkpoints: not a causal estimate of parameter count alone.

Main 3d5dea34b840cac07b99bb5d8320401fcd932987; prior hybrid candidate 34e2dafe9d58ccf4701a7981587603f2650a1bde. Both matched models use 12 fixed stage probes, 6 original dev scenarios, temperature 0, seed 42, 80 tokens, context 16384, one independent request per arm. Fixed has 4 arms; dev has 3. 132 total responses, 114 model calls, 18 deterministic gates. No paid API; electricity unmeasured.

| model | condition | calls | literal failures (dev) | exact (fixed) | time s |
|---|---|---:|---:|---:|---:|
| 05b | fixed_hybrid | 3 | - | 6/6 | 0.934 |
| 05b | fixed_modular | 12 | - | 0/6 | 4.643 |
| 05b | fixed_no_skill | 12 | - | 2/6 | 1.406 |
| 05b | fixed_old | 12 | - | 0/6 | 25.618 |
| 05b | dev_modular | 6 | 6/6 | - | 0.968 |
| 05b | dev_no_skill | 6 | 4/6 | - | 0.696 |
| 05b | dev_old | 6 | 0/6 | - | 13.08 |
| 15b | fixed_hybrid | 3 | - | 6/6 | 2.66 |
| 15b | fixed_modular | 12 | - | 3/6 | 13.169 |
| 15b | fixed_no_skill | 12 | - | 3/6 | 2.286 |
| 15b | fixed_old | 12 | - | 2/6 | 73.157 |
| 15b | dev_modular | 6 | 6/6 | - | 3.044 |
| 15b | dev_no_skill | 6 | 6/6 | - | 1.33 |
| 15b | dev_old | 6 | 1/6 | - | 37.474 |

Literal errors detect exact echo, SILENCE/empty/role-only, JSON and emergency greeting; miss paraphrase, old prompt copying, off-topic details and non-creative replies. Not humor scores. Exact gates are known rules; hybrid is given trusted events, not speaker recognition. Model calls are independent, not human/LLM judge. See all responses and separate qualitative notes.

Rights: original dev, existing public repository fixed probes only. No Oogiri scraping or cartoon data. Official Qwen 1.5B revision and SHA checked; Apache 2.0 model card. Oogiri-Master MIT code does not transfer to source data. AAAI six-axis https://arxiv.org/abs/2511.09133 and HumorBench https://arxiv.org/abs/2507.21476 are reference methods, not reproduced.

Latest main feedback: 2026-12-06 teacher summary, Kaneko and postshow read; no Dec 18 record in main inventory. Duo default, phone-side AI, Dais owns start/tsukkomi/end, real safety override. No protected script or production changes. Research site data path confirmed: products/anicca-products/apps/landing/data/research/comedybench-first-slice-2026-12-06-ja.json. Site publish OFF.

Next: independently evaluate short role demonstration vs none (not answers to evaluation prompts); then original training examples split by scenario families and real LoRA checkpoint if compute/disk allows. Keep independent holdout inaccessible for tuning, assess semantic creativity separately. No human, audience, voice, independent holdout or post-training in this run.

## Qualitative failure analysis (non-blind author inspection, not an independent judge)
- 1.5B modular and no-Skill each returned exactly SILENCE for all six fresh development prompts, even though each describes an active fictional scene. 0.5B modular returned SILENCE in five and echoed the partner in one. 0.5B no-Skill echoed three and returned SILENCE once. No positive evidence for improved spontaneous comedic action.
- 1.5B old Skill more often produced fluent responses but mostly paraphrased the existing setup or partner's words; e.g. moving: 「はい、新居に運べないよ。」; tent: 「はい、キャンプ用品店です。テントに風を入れないでください。出入口を縫い付けました。」; taxi: unrelated emergency greeting. 0.5B old Skill copied documentation or prior script details. Literal-failure zero on 0.5B old does not mean correct or funny.
- Plausible confound: every arm shares a wrapper specifying the SILENCE sentinel, without explicitly supplying active/improv status to the LLM in the dev prompt. The stronger checkpoint may follow this shared instruction more strictly; checkpoint comparison is not evidence for the causal effect of model size. Next isolate wrapper vs explicit active-state creative-only route at matched context, preserving hard gates outside generation. Include fresh dev, fixed untouched anchors, separate independent holdout.
