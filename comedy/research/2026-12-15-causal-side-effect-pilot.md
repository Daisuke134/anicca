# Causal side-effect recipe × model ablation (2026-12-15)
Status: native experiment completed; no promotion; site publish OFF.

Hypothesis: explicitly asking for a concrete unintended consequence of a fictional action, then attempting to resolve it on the next turn, produces stronger causal escalation than the prior scoped prompt. Compare two installed local model families (Qwen3 4B Instruct 2507 and Qwen2.5 1.5B, Q4_K_M), four new original settings, two arms, two free-running turns. Each model/arm carries its own first turn; same partner turns, safety override and decoding settings. Blocked by model, randomized within block. No new downloads or paid compute; electricity not measured. Official upstream model cards Apache-2.0 https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507 and https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct . Humor theory context: McGraw and Warren 2010 https://doi.org/10.1177/0956797610376073 ; this is not a reproduction of their human studies.

| Arm | Outputs | Mean chars | Length cap | Exact repeats /4 | Input tokens | Output tokens | Seconds |
|---|---:|---:|---:|---:|---:|---:|---:|
| qwen3:4b-instruct-2507-q4_K_M / control | 8 | 69.00 | 0 | 0 | 1746 | 412 | 12.66 |
| qwen3:4b-instruct-2507-q4_K_M / side_effect | 8 | 118.88 | 5 | 0 | 2467 | 686 | 26.73 |
| qwen2.5:1.5b / control | 8 | 42.88 | 0 | 0 | 1638 | 206 | 3.07 |
| qwen2.5:1.5b / side_effect | 8 | 55.25 | 1 | 0 | 2292 | 265 | 7.07 |

Nonblind qualitative review: 4B side-effect prompt often produced new events but drifted into long narrative, including unrelated magic and arbitrary effects; five outputs stopped at the token cap. Example C3 repeats the broad simultaneous-passenger motif but does not resolve the original event in T2; C4 loses the employee premise and invents magic. 1.5B primarily produces generic assistant responses; C4 candidate explicitly narrates its role. No verified causal escalation or humor gain.

Exact overlap audit against accessible previous frozen/dev/training files: {'files': 46, 'strings': 1114, 'exact': []}. No semantic or pretraining audit; exploratory dev, not independent holdout. Input length and presentation position differ; model-family comparison confounds scale, training and architecture. Truncation is an observed failure, not a humor score. Seven known deterministic router fixtures repeated in four arms: 28/28; not model-level or live safety. No independent human, judge, audience, voice or training evaluation.

Retain Dais start/end, duo default, phone-side role, partner punchline, peak closure, actual or uncertain danger interruption. Protected scripts and active Skill unchanged. Original synthetic scenes kept internally, training/release rights not asserted. Full raw outputs, frozen prompts, executable code and logs retained locally in ~/comedy-cycle-20261215-action-7ETEor/; public draft contains aggregate evidence only. Site implementation checked, publish OFF. Next: resolve training eligibility and compare matched-budget single-turn vs trajectory SFT, with frozen family split and actual free-running human-evaluated dev before independent holdout. Do not keep expanding prompt length without evidence. Record new authorized rehearsal/chat lessons immediately as evidence-linked candidate recipes.
