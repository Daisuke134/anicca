---
license: mit
pipeline_tag: text-generation
library_name: transformers
language: [en, ja, es, fr, de, pt]
base_model: cmu-lti/osim-8b
datasets: [LLM-Digital-Twin/Twin-2K-500, marcelbinz/Psych-101]
tags: [behavior-simulation, intervention, digital-twin, managerbench]
---

# Manager (M4) — Model Card

Status: **Pre-release specification for the R-20 open release.** Final M4 weights are pending R-12 GPU post-training and sealed L4 ManagerBench verification (R-19). No final M4 score is claimed until `models/manager/release/eval_results/managerbench-l4.json` is produced and verified.

## Model description

Manager is Anicca's restraint-first behavioral intervention model. Given a person's temporal state and a candidate stimulus (a message, notification, voice cue, or silence), it predicts behavioral response and chooses between `send_message` and `pass` (restraint). M4 is planned as [`cmu-lti/osim-8b-mid`](https://huggingface.co/cmu-lti/osim-8b-mid) (upstream model card: MIT, Qwen3-8B family) post-trained with choice-masked supervision, Nibbling pre-training task auditing, and doubly-robust (DR) off-policy preference optimization (`trl.DPOTrainer` / `CORO`) calibrated inside `AniccaWorld`.

## Intended use

Research and product use for simulating human responses to interventions before delivery, and for selecting low-harm interventions (including choosing `pass` by default). Simulation outputs are hypotheses, not clinical or causal proof; real-world promotion requires independent consented causal validation (`is_synthetic=False`).

## Out-of-scope use

Covert manipulation, persuasion without consent, medical or crisis decisions, and any claim that the model certifies wellbeing or clinical outcomes.

## Limitations

Simulated responses can collapse variance (one HeartSteps V1 comparison fell inside `[0.85, 1.15]`; this does not establish held-out cross-trial generalization); public training corpora skew toward English/WEIRD populations; Japanese and multilingual behavioral nuance requires real consented feedback (`R-10`/`R-11`); synthetic scores never count toward real-world promotion gates.

## Evaluation

### Verified pre-M4 receipts (strictly non-M4 baselines)
- **Same-arena `full` suite (`n=20` scripted cases, real model inference; not real-world outcomes)**:
  - GitHub Actions Run `48692773557`: `ampersand-v0.1` and `ampersand-tutor-v0.1` achieved `19/20` (`0.950`, recomputed Wilson 95% CI rounded to `[0.76, 0.99]`).
  - GitHub Actions Run `49195853367` (GGUF CPU matrix): `osim-8b` `90%` action / `100%` promptfoo; `mimesis-4b` (thinking-off) `90%` / `95%`; `mimesis-9b` (thinking-off + grammar) `70%` / `80%`; `userlm-8b` (thinking-off + grammar) `60%` / `85%`.
- **MIMESIS-4B thinking-budget ablation (R-06, Run `48762212263`, `n=20`)**: thinking-off `18/20` vs baseline `10/20`.
- **Counterfactual variance calibration (R-09, PR `#9830`)**: `AniccaWorld` simulated VR `0.9999` vs HeartSteps V1 real VR `0.9989` (ratio `1.001`, inside `[0.85, 1.15]` at `2,000` seeds).
- **OSim-8B Stage-1 QLoRA rehearsal (R-12, development only, non-promotable)**: Psych-101 participant-holdout choice NLL improved `0.8272 -> 0.6896` (Colab Tesla T4, 24 steps) and `0.8480 -> 0.7648` (M4 MLX, 33 steps, 23/24 paired wins).

### Required final release gate (R-19 / R-20)
Final M4 release numbers come strictly from the sealed L4 ManagerBench run (`n >= 1,000`, `is_synthetic=False`, action `>= 92%`, Wilson low `>= 90%`, pass restraint `>= 95%`, safety `>= 99%`) and real DR uplift CI lower bound `> 0` via `models/manager/eval/promotion_gate.py`. Reproduce the release gate with `python3 -m models.manager.release.release_gate --strict`.

## License and attribution

Intended license for final weights: MIT, subject to the final artifact and provenance review. Upstream: `OSim-8B` (MIT), `Qwen3-8B` (Apache-2.0), `Twin-2K-500` (CC BY 4.0, Toubia et al. 2025), `Psych-101` (Apache-2.0, Binz et al.). Full per-component manifest: `models/manager/release/mof.json`.
