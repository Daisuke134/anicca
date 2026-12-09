# ManagerBench — measured results

Every number below comes from a run whose inputs and scoring code are in
this repository or in the cited public source. Where a denominator is
small, we say so. Where we lost, we say so.

## 1. Frozen MaMe-Re v1 — behavior prediction (strict accuracy, non-tied n = 18)

Official frozen harness, same conditions for every arm.

| Arm | Strict accuracy | Correct |
|---|---|---|
| Qwen3-4B-Instruct-2507 (backbone control) | 0.6111 | 11/18 |
| Prior (train mean) | 0.6111 | 11/18 |
| Be.FM 1.5-4B | 0.5556 | 10/18 |

Be.FM does **not** beat the prior. With n = 18, one case is worth
0.0556 — read all three numbers as "indistinguishable at this size,"
which is itself the finding that motivates the v2 expansion.

## 2. First same-conditions run, 2026-11-17 — intervention prediction (Brier, lower is better)

| Model | Brier |
|---|---|
| Grok | 0.3547 |
| GPT | 0.3555 |
| Manager v1 | 0.3827 |
| Prior | 0.3869 |
| Claude | 0.4631 |

Floor and failure boundaries (added 2026-12-09, anicca-ops cycle37 FB-1):

- **Floor**: the `Prior` row (0.3869) is the floor — one constant
  population probability for every case, looking at no features.
  Manager v1 (0.3827) beats this floor by only 0.0042 and trails both
  frontier references (Grok 0.3547, GPT 0.3555). This surface shows no
  personalization advantage.
- **Where this does not work**: (a) this is one frozen same-conditions
  EBA slice, not evidence about real Anicca interventions — real logged
  intervention cases remain **0** (see "What is NOT measured yet");
  (b) Brier scores probability calibration on a single outcome, not
  uplift ranking — the related uplift gate (§4) is a FAIL;
  (c) no confidence intervals were computed for this table, so treat
  differences near the floor (±0.01) as unverified, not as wins.

## 3. First same-conditions run, 2026-11-17 — comedy / Ōgiri generation (0–10, higher is better)

| Model | Score |
|---|---|
| Grok | 7.58 |
| Claude | 6.58 |
| GPT | 5.17 |
| Manager v1 | 1.92 |

**Manager v1 is an honest negative result**: it does not beat the prior
or the frontier models on either surface. The bottleneck is training
data — specifically, the app does not yet log chosen interventions with
their assignment probabilities, so real intervention cases number 0
(see README "Known gaps").

## 4. MG-06 uplift protocol — Hillstrom randomized e-mail experiment

Scoring dtype pinned to fp32 (a protocol requirement; bf16 logit noise
exceeds the probability differences this metric ranks). Full protocol
and reproduction commands: [`models/manager/v0/`](../../models/manager/v0/).

Frozen test subsample, n = 1,000 (seed 0, stratified), ATE 0.0455,
random p95 = 0.0715. Gate: lower 95% CI > random p95.

| Arm | Qini AUC | 95% CI | AUUC | uplift@30% |
|---|---|---|---|---|
| Population prior | 0.0000 | — | 0.0000 | 0.0749 |
| T-learner (logistic regression) | 0.1017 | [0.0079, 0.2128] | 0.0479 | 0.0671 |
| Base model (SmolLM2-135M-Instruct) | 0.0739 | [−0.0458, 0.1853] | 0.0345 | 0.0753 |
| Manager v0 (post-trained) | 0.0041 | [−0.0839, 0.1045] | 0.0027 | 0.0746 |

No arm passes the gate on the subsample (the subsample costs statistical
power; on the full frozen test the T-learner passes the pre-registered
H1: Qini 0.0712, CI [0.0437, 0.0997] vs random p95 0.0201). Manager v0
shows **no measurable uplift skill**: its CI crosses zero and its point
estimate is below the untrained base model. Training itself was healthy
(loss 0.82 → 0.09); the model learned the outcome distribution, not the
contrast between arms. That is the v0 result, and we do not dress it up.

## 5. BehaviorBench (external, adopted as-is)

UMich Foreseer BehaviorBench (arXiv 2606.24162; code MIT; data
CC BY-NC-ND 4.0), run under its official harness. Small local runs,
2026-11-10, personality-score prediction (`pers_score_pred`, MAE, lower
is better): Be.FM 1.5-4B 6.52, Qwen3-4B backbone 6.48. Full-coverage
receipts for the frozen replay are under
[`files/eval/`](../../files/eval/) and aggregate through
`files/eval/managerbench/run.py` (260 family/task/condition rows,
10 incomplete arms, no pooled score — cross-family pooling is refused
by design).

## 6. Twin-2K-500 — digital-twin fidelity (external public benchmark)

Dataset: LLM-Digital-Twin/Twin-2K-500 (Hugging Face, CC BY 4.0; 2,058
people, 500+ questions each, 17 tasks; Toubia et al., "A Mega-Study of
Digital Twins", arXiv 2509.19088). Pre-registration and cycle records:
Anicca evaluation-loop cycles 25 and 31 (2026-12-09, PF-1 rule: every
twin score is reported next to a no-persona population baseline).

Reference frame on this benchmark:

| Quantity | Value | Source |
|---|---|---|
| Published twin accuracy (GPT-4.1, full persona, holdout) | 0.722 | Twin-2K-500 paper |
| Human test–retest ceiling | 0.817 | Twin-2K-500 paper |
| Random guessing | 0.591 | Twin-2K-500 paper |
| Population-mean baseline (no persona) | 0.722 | our recomputation on the public data |
| Personalization uplift over the no-persona baseline | **+0.000** | 0.722 − 0.722 |

Read this the way we do: the benchmark's published twin score equals
the population-mean baseline, so measured personalization lift on this
benchmark is zero (the paper documents the same shape as
"insufficient individuation"). A twin that cannot beat "answer with
the population average" is not personalized yet. We say so.

Our own pre-registered frozen run on this dataset (200 people × 108
wave-4 categorical targets; sample SHA-256
`fad72023844ac11bf4de97f735dc129f1e3b7d9d5c93d71cc0840d71d4cf36dc`;
model openai/gpt-4.1-nano, temperature 0, one run, no tuning; harness,
forecast written before any score was seen, and full receipts in
[`benchmarks/twin2k500/`](../twin2k500/)):

| Arm | Accuracy |
|---|---|
| Twin, LONG (demographics + 44-item Big Five) | 0.4056 |
| Demographics only (DEMO) | 0.4005 |
| Population-mode baseline | 0.5205 |
| Test–retest ceiling (same people) | 0.7126 |

Our current model does not beat the population-mode baseline on this
subset (paired LONG−DEMO +0.5pt, 95% CI [−0.9, +2.0]; LONG −
population-mode −11.4pt). Personalization lift: **+0.000**, consistent
with the reference frame above. Small denominators are noted where
they apply: n = 200 people, 16,316 scored cells per arm.

## What is NOT measured yet

- Real intervention cases from the Anicca app: **0** (logging gap,
  README "Known gaps" #1).
- ManagerBench v2 (expanded frozen set, ~200 cases): planned, unmeasured.
- Psych-101 / Psych-201 full-frame scores for Manager v0/v1 under the
  Centaur protocol: runs in progress; no numbers are claimed here until
  their receipts land in this repository.
