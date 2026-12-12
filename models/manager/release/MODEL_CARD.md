---
license: mit
pipeline_tag: text-generation
library_name: transformers
language: [en, ja, es, fr, de, pt]
base_model: cmu-lti/osim-8b
datasets: [LLM-Digital-Twin/Twin-2K-500, marcelbinz/Psych-101]
tags: [behavior-simulation, intervention, digital-twin, managerbench]
---

# Manager (M4) — model card draft

Status: **draft for the R-20 open release. The weights described here are not trained yet** (R-12 needs GPU budget) and will only be released after the sealed L4 ManagerBench check (R-19) passes. Nothing in this card is a measured result until `eval_results/managerbench-l4.json` exists.

## Model description

Manager is Anicca's behavioral foundation model: given a person's situation and a candidate stimulus (a message, a notification, or silence), it predicts the response and chooses between two tools, `send_message` and `pass`. M4 is planned as OSim-8B (MIT, Qwen3-8B family) post-trained with choice-masked supervision and doubly-robust off-policy RL inside AniccaWorld.

## Intended use

Research and product use for simulating human responses to interventions before they reach real people, and for choosing low-harm interventions (including choosing `pass`). Real outcomes still require independent causal validation; a simulation is a hypothesis, not reality.

## Out-of-scope use

Covert manipulation, persuasion without consent, medical or crisis decisions, and any claim that the model certifies wellbeing or awakening.

## Limitations

Simulated responses can collapse variance (checked with the Twin-2K-500 variance-ratio band [0.85, 1.15]); training data skews to WEIRD survey populations; Japanese and other non-English behavior is under-represented; synthetic evidence never counts as real-world uplift.

## Evaluation

Release numbers come only from the sealed L4 ManagerBench run (n ≥ 1,000) and the doubly-robust real-world uplift check in `models/manager/eval/promotion_gate.py`. Reproduce the release check with `python3 -m models.manager.release.release_gate --strict`.

## License and attribution

Weights: MIT. Upstream: OSim-8B (MIT), Qwen3-8B (Apache-2.0), Twin-2K-500 (CC BY 4.0, Toubia et al. 2025), Psych-101 (Apache-2.0). Full per-component list: `models/manager/release/mof.json`.
