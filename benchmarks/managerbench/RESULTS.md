# ManagerBench — measured results

Every number below comes from a run whose inputs and scoring code are in
this repository or in the cited public source. Where a denominator is
small, we say so. Where we lost, we say so.

This file is the canonical measured-results document. The internal
Twin-2K battery companion lives in the private ops repo
(team/bench/RESULTS.md; its master matrix is LEADERBOARD.md) — the same
numbers are not grown separately in two places.

Claims are validated per claim (teardown #1747): a number supports only
the claim it was measured under, and synthetic participants are not
claimed as a general-purpose replacement for humans. See the §4
effect-reporting convention and the §8 cross-layer check.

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

Artifacts: Be.FM and prior rows —
[`files/eval/managerbench/receipts/befm-actions-42773122099.json`](../../files/eval/managerbench/receipts/befm-actions-42773122099.json)
(n = 24 cases, 18 non-tied; model and adapter SHA-256 pinned inside;
source run: life-manager Actions 42773122099; identical prompts and
scoring as BFM-02). Backbone-control row (Qwen3-4B, BFM-02): run
contract
[`docs/research/manager/verification/BFM02_20261107.md`](../../docs/research/manager/verification/BFM02_20261107.md)
and workflow
[`.github/workflows/manager-bfm02-qwen3-mame-cpu.yml`](../../.github/workflows/manager-bfm02-qwen3-mame-cpu.yml);
its score JSON is a GitHub Actions artifact
(`bfm02-real-qwen-human-meme-eval.json`), not committed to this
repository. Frozen context split:
[`products/manager/evals/data/mame_fixed_context_splits_v1.json`](../../products/manager/evals/data/mame_fixed_context_splits_v1.json).
Offline aggregation of all arms with SHA-256 of every source pinned:
[`files/eval/managerbench/baseline-2026-11-15.json`](../../files/eval/managerbench/baseline-2026-11-15.json)
via [`files/eval/managerbench/run.py`](../../files/eval/managerbench/run.py).

## 2. First same-conditions run, 2026-11-17 — intervention prediction (Brier, lower is better)

| Model | Brier |
|---|---|
| Grok | 0.3547 |
| GPT | 0.3555 |
| Manager v1 | 0.3827 |
| Prior | 0.3869 |
| Claude | 0.4631 |

Artifacts: raw scores with per-case predictions —
[`models/manager/api/bench/results-2026-11-17.json`](../../models/manager/api/bench/results-2026-11-17.json)
(`intervention` key: 8 Hillstrom cases, per-arm Brier and prediction
vectors); harness
[`models/manager/api/bench/run_bench.py`](../../models/manager/api/bench/run_bench.py).

## 3. First same-conditions run, 2026-11-17 — comedy / Ōgiri generation (0–10, higher is better)

| Model | Score |
|---|---|
| Grok | 7.58 |
| Claude | 6.58 |
| GPT | 5.17 |
| Manager v1 | 1.92 |

Artifacts: raw scores —
[`models/manager/api/bench/results-2026-11-17.json`](../../models/manager/api/bench/results-2026-11-17.json)
(`comedy` key: answers, scores, judge); harness
[`models/manager/api/bench/run_bench.py`](../../models/manager/api/bench/run_bench.py).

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

Effect-estimate reporting convention (standing, from teardown #1747,
arXiv 2612.06451, https://arxiv.org/abs/2612.06451 — reporting
structure copied, no numbers borrowed): every effect estimate in this
file is reported as a 4-part set — **direction** (sign, and whether it
matches the human/reference direction), **magnitude** (point estimate
with CI), **significance** (CI / pre-registered gate verdict), and
**saturation** (a floor/ceiling-saturated response can manufacture
"agreement"; saturated agreement is not counted as success). When the
human benchmark effect is itself non-significant, reproducing a zero
effect is also a verification target, not a free pass. The §4 table
above predates this convention: direction, magnitude and the CI gate
are reported; saturation does not apply to uplift ranking metrics.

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

Layer: **individual** (3-layer report, §8).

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

### Frozen forecast outcomes (FC-1)

The six forecasts frozen before any score was seen are in
[`benchmarks/twin2k500/FORECAST.md`](../twin2k500/FORECAST.md). Outcomes
below come from [`results.json`](../twin2k500/results.json) in the same
folder (200 people, one run, no tuning). Misses are listed as misses.

| # | Forecast (frozen) | Measured | Outcome |
|---|---|---|---|
| 1 | Twin beats population-mode by at least 3 pts | LONG - population-mode = -11.4 pts (95% CI [-12.7, -10.2]) | Falsified |
| 2 | Twin does not reach the test-retest ceiling | LONG 0.4056 vs ceiling 0.7126 | Confirmed |
| 3 | Panel MAE above 5 pts on at least half of the 20 questions | 4 of 20 questions above 5 pts (QID9_5 48.0, QID9_7 15.0, QID9_20 10.5, QID9_6 6.0). Mean MAE 5.675 pts is driven by QID9_5 | Falsified |
| 4 | Variance ratio below 1 (collapse) | Mean ratio 0.950; 9 of 20 questions below 1; median 1.0009. One question collapsed (QID9_5, ratio 0.000); the other 19 lie between 0.861 and 1.085 | Confirmed on the mean, but it is a single-question collapse. We do not claim general shrinkage |
| 5 | Long beats short by 0 to 4 pts (about 40% chance the interval excludes 0) | LONG - SHORT = +1.07 pts, 95% CI [-0.49, +2.64]; SHORT accuracy 0.3948 | Point forecast inside the range. Interval includes 0 and the mean is below +2, so the pass rule "depth helps" is **not shown** |
| 6 | Long stays below the test-retest ceiling | LONG 0.4056 vs 0.7126 | Confirmed |

Limit: one model (openai/gpt-4.1-nano), 200 people, wave-4 categorical
targets only. Retrospective on public data, not evidence about future
prediction.

## 7. Swap-control — signal attribution (pre-registered, Twin-2K protocol)

Layer: **individual** (3-layer report, §8).

Pre-registered on anicca-ops #1562 (2026-12-10, before any score was
seen; method borrowed from arXiv 2611.28692, no numbers borrowed).
Question: in persona-conditioned prediction, does the signal come from
the person's own parts — (S1) profile/persona, (S2) past answers — or
from the population mean?

Run: 15 people × 5 conditions = 75 calls (openai/gpt-4.1-mini via
OpenRouter, temperature 0, 0 failures). Official json2csv scoring,
official column ranges; deciles from all 2,058 people (wave 1–3);
1,416 cells valid in every condition. 95% CIs: participant bootstrap
(1,000 resamples). Cost: ≤ $1.32 (key-usage delta, upper bound).

| Condition | MAD accuracy | 95% CI |
|---|---|---|
| Human test–retest (ceiling) | 0.845 | [0.820, 0.868] |
| Population mean (person excluded) | 0.743 | [0.723, 0.760] |
| C0 own S1+S2 | 0.721 | [0.690, 0.752] |
| C1 others' S1 + own S2 | 0.720 | [0.676, 0.762] |
| C2 own S1 + others' S2 | 0.741 | [0.712, 0.768] |
| C3 others' S1+S2 | 0.719 | [0.694, 0.747] |
| C4 no persona | 0.706 | [0.681, 0.736] |
| Random | 0.598 | - |

Pre-specified primary contrast: **C0 − C3 = +0.001 [−0.019, +0.022]**
— CI includes 0. Verdict (per the registered rule): "personalization
signal not detected". On this set, the person's own persona is
indistinguishable from a random other person's. No twin advantage is
claimed. Secondary: C0 − population-mean = −0.022 [−0.044, −0.00002];
component attribution (C0−C1 vs C0−C2) = "not separable" (CI of the
difference of differences includes 0). Assignment-table hash recorded
before scoring; negative result published as-is.

Limits: retrospective holdout evaluation of existing data, not proof
of future behavior prediction or intervention effect. **n = 15
people, one model, one run** (temperature 0). Paper-wide reference
values (0.817/0.722/0.591) come from different n and must not be
mixed with this table; same-cell scoring means the baselines above do
not match paper values.

Update (2026-12-10, anicca-ops #1731): the same swap question at
n ≈ 2,058 people per configuration (SYN-DIGITS bundled twin outputs,
13 configurations, same MAD-accuracy protocol, pre-registered before
scoring) found T − S (own twin − other person's twin) positive in all
13 configurations, +0.007 to +0.026, every 95% CI excluding 0, while
T − P (own twin − population mean) is negative in 11 of 13
configurations (max −0.043). The individual-level signal exists but is
small and does not close the gap to the population mean. The "not
detected" verdict above reflects the low power of n = 15, not absence
of signal. Those twin outputs are the paper authors' artifacts, not
regenerated by us; retrospective, not proof of future prediction.

## 6–7. 軸別報告カード (5-axis report card, twin sections)

Per the report-card method (teardown #1744, arXiv 2612.08240 — axis
separation requires interventions; a single score cannot identify
which stage fails). Each row: the evidence we hold, and the only
claim that evidence permits.

| Axis | Evidence (§6, §7) | Permitted claim |
|---|---|---|
| Representation (does z encode what matters) | §6 LONG vs DEMO ablation: +0.5pt paired, 95% CI [−0.9, +2.0] crosses 0. §7 C1/C2 swaps show no detectable drop from removing own S1 or S2 | The 44-item Big Five persona adds no detectable signal for behavior prediction in these runs. Nothing stronger |
| Generalization (how the model fills unspecified z) | §6 LONG − population-mode = −11.4pt; §7 C0 − population-mean = −0.022 [−0.044, −0.00002] | Persona conditioning does not beat answering with the population average; no generalization advantage detected |
| Realization (gap to the human distribution) | §6 twin 0.4056 vs test–retest 0.7126; §7 C0 0.721 vs retest 0.845 | Far below human test–retest consistency on both subsets |
| Measurement (scorer identity, independent reference) | Official json2csv + official column ranges; pinned sample hashes; pre-registered forecasts before scoring; PF-1 no-persona baseline rule on every twin score | Scoring is reproducible and inputs are pinned. Scorer validity itself is unverified (no independent second scorer) |
| Sampling / coverage | §6 n = 200 people × 16,316 cells/arm; §7 n = 15 people × 1,416 cells; participant-bootstrap CIs on all contrasts | Statements hold for these subsets only. No generalization to other populations, questions, or models |

## 8. 層別ツイン報告 (3-layer fidelity: individual / process / population)

Layer method from teardown #1745 (MarketingSynth, arXiv 2612.05544,
https://arxiv.org/abs/2612.05544 — reporting structure copied, no
numbers borrowed). The paper separates twin fidelity into three layers
that fail independently: **individual** (matched synthetic–human
correspondence per respondent), **process** (intermediate constructs
and construct–outcome relationships), and **population** (marginal
distributions, covariance and structure at the aggregate level).
Improving one layer implies nothing about the others, so we report
them separately.

| Layer | What it measures | Evidence we hold | Permitted claim |
|---|---|---|---|
| Individual | Per-respondent match: does the twin reproduce this person's own answers (accuracy / correlation vs human) | §6 Twin-2K-500 (n = 200 people, 16,316 cells/arm), §7 swap-control (n = 15 people, 1,416 cells), and the #1731 swap on SYN-DIGITS bundled outputs (n ≈ 2,058 people per configuration, 13 configurations) | An individual-level signal exists but is small (#1731: own twin − other twin +0.007 to +0.026, all 13 CIs exclude 0) and does not beat the population mean (T − P negative in 11/13). §6/§7 runs showed no detectable lift at their smaller n. Far below the human test–retest ceiling. This is the only layer we measure today |
| Process | Intermediate reasoning: do construct–outcome relationships match the human ones | None. The twin harness elicits the final answer directly; no intermediate-construct elicitation exists | Unmeasured. No process-fidelity claim of any kind |
| Population | Aggregate shape: marginal distributions, covariance, and construct–outcome structure vs the human population | Adjacent only. §6 uses the human population's per-question mode as a baseline — a baseline comparison, not a distribution or covariance divergence measurement | Unmeasured. No population-fidelity claim of any kind |

Paper-reported reference points (the paper's numbers, not ours, not
verified by us): behavioral persona grounding moved individual
fidelity from r = .067 (demographics alone) to r = .489, and 25–200
human respondents sufficed for population calibration of compression
and distortion. We cite these as the source of the method only.

Cross-layer check — "population-best ≠ individual-best" (standing, from
teardown #1747, arXiv 2612.06451, https://arxiv.org/abs/2612.06451 —
reporting structure copied, no numbers borrowed): whenever two or more
configurations are scored on both a population-layer metric and an
individual-layer metric, we report the rank agreement between the two
orderings (Kendall's tau, with the per-configuration ranks) next to
the scores. A configuration that ranks best on one layer is never
called "best" overall from that layer alone; the paper's central
finding is that these orderings can diverge (their numbers, not
verified by us: their best-distribution configuration had among the
worst individual MAE). Current status: not computable — the population
layer has 0 measurements (table above). This row activates with the
first population-layer measurement.

## 9. Unseen-condition splits and surface/behavior separation (standing, #1749)

Method from teardown #1749 (RUSTLeD, arXiv 2612.02238,
https://arxiv.org/abs/2612.02238 — reporting structure copied, no
numbers borrowed). Two standing rules:

**Rule 1 — unseen-condition split.** Every twin/persona score in this
file states what was excluded from any training or adaptation, and a
score counts only situations (contexts, counterpart strategies) absent
from training. A policy shift between train and test is part of the
design, not an accident. Per-section status today:

| Section | Split / unseen-condition status |
|---|---|
| §1 MaMe-Re | Frozen context-disjoint split (160 train / 40 validation / 50 test context IDs, no overlap; 24 held-out contexts, seed 20261107 — per the receipt's holdout note) |
| §4 MG-06 uplift | Frozen test subsample (n = 1,000, seed 0); split definition and training protocol in [`models/manager/v0/`](../../models/manager/v0/) |
| §6 Twin-2K, §7 swap-control | Prompt-only arms (temperature 0, no fine-tuning on any benchmark data): every scored item is unseen by construction. Sample SHA-256 pinned in §6 |

Forward rule: once a post-trained twin/manager arm is evaluated on
nudge conversations or rollouts, scoring happens only on situations
and counterpart strategies absent from its training (a counterfactual
policy split, closed-loop), and the split is named next to the score.
The paper's prompt-only simulators failed exactly here (their numbers,
not verified by us: far from humans against unseen agents), so no
claim about rollout behavior is made from seen-condition scores.

**Rule 2 — surface match and behavior match are separate rows.**
Nudge-conversation evaluation never reports one merged "similarity"
number. Surface match (style, turn length, response distribution) and
behavior match (outcome calibration — goal/engagement rates vs the
human reference, deep-turn dynamics at t ≥ 3, repetition rate) are
reported as separate rows: surface agreement does not imply behavior
calibration (the paper's SFT baseline matched the surface while
over-achieving goals 2.6× — their number, not verified by us).
Status: **unmeasured** (0 real intervention cases); applies to the
nudge-conversation evaluation in #1740 alongside the update-selection
diagnostic (#1746).

## 10. Question-type split for nudge-prediction reporting (standing, #1763)

Method structure from the Macromill Embrain synthetic-survey pilot coverage
(https://www.digitaltoday.co.kr/en/view/74853/can-ai-replace-consumer-surveys-macromill-embrain-to-release-synthetic-survey-pilot-results-june-30
— idea only; the article carries no numbers and every vendor claim there
is unverified; nothing is borrowed). Rule pre-registered on anicca-ops
#1562 (issuecomment-7568645905) before any computation.

**Rule.** Nudge-prediction evaluation (MG-04 line) is never reported as
one merged score. Questions are split into behavior questions (did/will
you do it — facts or intentions about action) and rating questions (is it
good/important/satisfying — evaluations), and accuracy is reported per
type in separate rows. Type assignment follows a mechanical rule on
question wording and response scale, frozen before the run; unclassifiable
questions go in an explicit "unclassified" row, never dropped.

**Weak areas first.** When the per-type accuracies differ, the weaker
type is stated on the row, not omitted. Any claim about nudge prediction
is limited to question types where a small gap was actually measured;
no generalization to unmeasured types.

Status: **unmeasured** (0 real intervention cases). Existing measured
nudge-prediction rows will be audited for whether stored raw predictions
allow a type-split re-aggregation; any re-aggregation is pre-registered
first (numbers frozen before computation).

## 11. SC-1 Phase A — simulation-workload characterization (pre-registered, #1784)

Measurement practice copied from ScaleSim (arXiv 2601.21473,
author-reported and not independently reproduced here; their 1.74x
serving speedup is **their** number, we claim nothing about it):
observe sparse agent activation and invocation distance **before**
claiming anything about scale. Pre-registration:
anicca-ops #1562 (issuecomment-7571309436), frozen before any
measurement. N = 1,000 agents x 200 steps, seed 20261210, deterministic
generator (stdlib only).

| Workload pattern | Active fraction (median) | Active fraction (p90) | Max simultaneous active | Invocation distance p50 | p90 |
|---|---|---|---|---|---|
| independent (AgentSociety-style) | 0.168 | 0.184 | 288 | 3 | 11 |
| interaction (Generative-Agents-style) | 0.153 | 0.170 | 226 | 6 | 18 |
| diffusion (BFS cascade, bursty) | 0.000 | 0.015 | 549 | 20 | 36 |
| anicca-tick (our circadian society-sim shape) | 0.105 | 0.296 | 367 | 7 | 27 |

Reading: all four patterns are sparsely activated on a per-step basis
(the diffusion pattern is bursty: idle most steps, up to 54.9% during a
cascade). Our planned tick-driven society sim sits in the same sparse
regime (median 10.5%, evening-peak p90 29.6%) — the workload property
the serving literature exploits exists in our shape. Invocation
distance (oracle, computed on the frozen schedule) is short-tailed for
independent/interaction and long-tailed for diffusion/tick.

Frozen-prediction check (pre-registration prediction 1): anicca-tick
median active fraction was predicted in 5-30%; measured 10.5% — hit.

Caveats: schedules are synthetic and parameter-dependent (grid size,
thresholds, durations are pinned in the generator, not learned from
real usage); invocation distances are oracle values from the frozen
schedule, not estimates from a running system.

Artifacts: generator
[`benchmarks/managerbench/sc1/workload_characterization.py`](sc1/workload_characterization.py)
(parameters frozen in source), raw per-step schedules and summary with
schedule SHA-256s
[`benchmarks/managerbench/sc1/out/`](sc1/out/)
(`sc1-phaseA-summary.json`). Reproduce:
`python3 benchmarks/managerbench/sc1/workload_characterization.py --out-dir /tmp/sc1-out`.

## What is NOT measured yet

- SC-1 Phase B (agent-count sweep vs GPU memory/throughput on SGLang + Qwen2.5-7B with vanilla-SGLang and HiCache off-the-shelf baselines): pre-registered on anicca-ops #1562 (issuecomment-7571309436, method from arXiv 2601.21473, https://arxiv.org/abs/2601.21473, author-reported); not executed — no GPU secured yet (rental capped at $30, credit applications pending) — no numeric claims.
- Per-agent LoRA-adapter memory track (ScaleSim manages LoRA + prefix; SC-1 measures the prefix track only): not measured — no numeric claims.

- Real intervention cases from the Anicca app: **0** (logging gap,
  README "Known gaps" #1).
- ManagerBench v2 (expanded frozen set, ~200 cases): planned, unmeasured.
- Process-layer twin fidelity (intermediate constructs → outcomes): **0** measurements (3-layer split, §8, #1745).
- Population-layer twin fidelity (marginal / covariance / structure divergence): **0** measurements (3-layer split, §8, #1745).
- Placebo-rollout control (does contingent simulation beat non-contingent replay at matched compute): design pre-registered on anicca-ops #1746 (issuecomment-7560746869, method from arXiv 2612.12613, https://arxiv.org/abs/2612.12613); not executed — 0 real intervention cases.
- Update-selection diagnostic for nudge-effect prediction (changers vs stable people reported separately): same pre-registration; applies to #1740 and #1742 when outcome data exists.
- Nudge-conversation surface vs behavior match (style match vs outcome calibration, separate rows): **0** measurements; rule registered in §9 (#1749), applies to #1740.
- Blinded comparison with negative controls for twin/nudge response evaluation: design pre-registered on anicca-ops #1751 (issuecomment-7562864089, method from arXiv 2612.07594, https://arxiv.org/abs/2612.07594); not executed — no numeric claims.
- Distortion triple for suffering-measurement validation (accurate info / distorted report / correction-eliciting action) and Gatekeeper–Actor separation for twin conversation generation: designs pre-registered on anicca-ops #1752 (issuecomment-7563388938, method from arXiv 2612.00262, https://arxiv.org/abs/2612.00262); not executed — no numeric claims.
- Nudge-acceptance scoring rules (no-response/instant-close scored as non-match, never vacuously correct; declining an unsuitable nudge is an explicit correct-refusal case): rule pre-registered on anicca-ops #1562 (issuecomment-7563914805, method from arXiv 2605.08334, https://arxiv.org/abs/2605.08334); applies to #1740/#1742 when data exists.
- Environment-input ablation on twin accuracy (FULL / NO-HIST / NO-ATTR / NO-PERSONA on the pinned Twin-2K sample): pre-registered in the same comment with forecast and $20 cost cap; **executed 2026-12-10** (800/800 calls, $2.221 key-usage delta, receipts in benchmarks/twin2k500/twin2k500_ablation_results.json, harness twin2k500_ablation.py). MAD accuracy (common cells, n=200 people, 15,729 cells): FULL 0.595 / NO-HIST 0.538 / NO-ATTR 0.592 / NO-PERSONA 0.544. Contrasts (participant bootstrap 1,000): FULL-NO-HIST +0.057 [+0.040, +0.074]; FULL-NO-ATTR +0.003 [-0.007, +0.012]; FULL-NO-PERSONA +0.051 [+0.034, +0.067]. Reading: past answers carry the detectable signal; the profile block adds nothing detectable over past answers. Forecast check per the registered rule: no contrast's 95% CI lower bound exceeded 0.05 (max 0.040), so the registered miss criterion was not triggered; the point estimates for two contrasts did exceed the registered |delta| <= 0.03 expectation and that is reported as-is. Situation inputs (time/location) do not exist in Twin-2K — registered as a known gap. Note: MAD accuracy here is not the §6 exact-match metric; absolute values are not comparable to §6.
- Counterfactual shared-context nudge evaluation (same situation, persona-only changes, scored on correct change) and preference-inference vs nudge-execution split scoring: designs pre-registered on anicca-ops #1754 (issuecomment-7564456946, method from arXiv 2612.01475, https://arxiv.org/abs/2612.01475); not executed — no numeric claims.
- Nudge-prediction evals split by question type (behavior vs rating, separate rows, weak type stated, claims limited to measured types; unclassified questions kept, never dropped): rule pre-registered on anicca-ops #1562 (issuecomment-7568645905, idea from the Macromill Embrain pilot coverage, https://www.digitaltoday.co.kr/en/view/74853/can-ai-replace-consumer-surveys-macromill-embrain-to-release-synthetic-survey-pilot-results-june-30); not measured — 0 real intervention cases, section 10 holds the standing rule, no numeric claims.
- Stated vs revealed preference signals (stored separately in the twin record, never merged, neither privileged as truth) and their per-user agreement row (Spearman rho of stated importance ranks vs revealed weights, with exclusion counts and excluded-vs-kept attribute differences disclosed): design pre-registered on anicca-ops #1755 (issuecomment-7565136172, method from arXiv 2612.01609, https://arxiv.org/abs/2612.01609); not measurable yet — behavior logs have not arrived, no numeric claims.
- Incremental-validity test (does adding stated preferences improve twin prediction: holdout contrast with participant-bootstrap CI, zero published as-is; Twin-2K version freezes the stated-importance column list before any run): design pre-registered in the same comment; not executed — no numeric claims.
- Post-cutoff-data-only rule for social-simulation validation (evaluation real data restricted to surveys/logs collected after the model's training cutoff; pre-cutoff public data for development/tuning and a separate familiarity-contrast row only; dev/tune/test on separate datasets; rare cells evaluated in their own frame) and reference-noise handling for group-level evaluation (error against a single reference includes that reference's sampling noise; two independent reference halves with dot-product noise cancellation, split count and seed frozen before runs; single-reference cases downgrade conclusion strength; ESS-equivalent reporting unit registered as a term): rules pre-registered on anicca-ops #1562 (issuecomment-7565573738, method from arXiv 2612.13424, https://arxiv.org/abs/2612.13424); applies to #1736/#1737 — no numeric claims.
- Individual-difference recovery test (does the twin representation correlate with independently measured traits such as Big Five, scored against shuffled-person null and an unconstrained-baseline ablation; prompt-based twins get the output-level version, labelled as such) and situation-invariance test (same person across task contexts: representation stability plus a task-label probe that must be indistinguishable from chance; a detected leak is a fail, published as-is): designs pre-registered on anicca-ops #1757 (issuecomment-7566113018, method from arXiv 2612.08260, https://arxiv.org/abs/2612.08260); not executed — no learned twin embedding exists yet (#1730 is prompt-based), rows report not-measurable until then — no numeric claims.
- Intervention-information incremental test (does telling the twin the assigned regimen improve individual prediction: regimen-known vs regimen-unknown contrast on randomized intervention data, participant-bootstrap CI, plus a secondary check that predicted between-arm differences match observed endpoint differences; same information-barrier shape as the #1743 swap control): design pre-registered on anicca-ops #1562 (issuecomment-7566606168, method from arXiv 2612.01795, https://arxiv.org/abs/2612.01795); not executed — 0 real intervention cases, rows report not-measurable until randomized data arrives — no numeric claims.
- Behavior-log vs self-report reconciliation gap as a required social-simulation metric (mechanically cross-check stated places/people in self-reports against same-day behavior logs, report mismatch rate with CI; never read effects from ceiling-pinned self-reports): design pre-registered on anicca-ops #1562 (issuecomment-7567129880, method from doi 10.65638/2978-882x.2026.2.09, https://doi.org/10.65638/2978-882x.2026.2.09); not executed — social sims (#1736/#1737) not implemented, rows report not-measurable until then — no numeric claims.
- Model-initialization calibration table mandatory next to every population-level simulation result (model-default mean/variance beside human-reference mean/variance, or explicit no-reference; single-model/single-seed limits stated on the row): reporting rule pre-registered on anicca-ops #1562 (issuecomment-7567129880); applies to all future rows — no numeric claims.
- Leave-one-person-out (LOPO) as the default cross-validation for twin evaluation (person-level holdout; preprocessing such as dimensionality reduction re-run inside each training fold; small-n fallback is k-fold by person, never record-level random splits; existing #1730-line rows to be audited for split level): rule pre-registered on anicca-ops #1562 (issuecomment-7567621931, method from doi 10.21203/rs.3.rs-11944469/v1, https://doi.org/10.21203/rs.3.rs-11944469/v1); applies to all future rows — no numeric claims.
- Traditional-statistics baseline row mandatory in every twin/nudge comparison table (e.g. persistence, hot-deck/nearest-neighbor, simple regression; a loss to the baseline is published as-is, never hidden; aggregate match and individual-level correctness are separate rows): rule pre-registered on anicca-ops #1562 (issuecomment-7569389668, method from arXiv 2612.09959, https://arxiv.org/abs/2612.09959); applies to all comparison tables — no numeric claims.
- Pre-scoring audit of non-response/refusal/boilerplate rates (empty or template replies never count as success; boilerplate detection rule frozen before runs; mismatch vs human non-response rate disclosed on the row): rule pre-registered on anicca-ops #1562 (issuecomment-7569389668, method from arXiv 2612.09959); applies to #1730/#1740/#1742/#1743 lines — no numeric claims.
- Simulation-validity checks split into calibration vs holdout (calibration data never reported as validation; holdout is human evaluation or real logs untouched by calibration, split/seed frozen before runs; domains where counterfactuals are unobservable are labelled preliminary evidence): rule pre-registered on anicca-ops #1562 (issuecomment-7569490608, method from arXiv 2612.02437, https://arxiv.org/abs/2612.02437); applies to MG-06/#1743 lines — no numeric claims.
- Nudge selection reported as gap to an approximate-oracle upper bound (hindsight-best or ensemble-best oracle, approximation method and its ceiling caveat frozen before runs; absolute-only scores downgrade conclusion strength): rule pre-registered on anicca-ops #1562 (issuecomment-7569490608, method from arXiv 2612.02437); applies to #1740/#1742 — no numeric claims.
- Psych-101 / Psych-201 full-frame scores for Manager v0/v1 under the
  Centaur protocol: runs in progress; no numbers are claimed here until
  their receipts land in this repository.
