# Intervention prediction: how to read the 2026-11-17 Brier table

`benchmarks/managerbench/RESULTS.md` §2 ranks arms by Brier on 8 Hillstrom
cases chosen by `run_bench.load_cases()`: the first 4 visits and the first 4
non-visits. That table cannot rank models, for three reasons.

1. **The sample is 50% visits; the test split is 12.9% (1,650 / 12,808).**
   On a 50/50 sample a constant 0.5 forecast scores Brier 0.25, better than
   every published arm. A forecast of the true population rate scores 0.3878,
   so being calibrated is punished.
2. **Coverage differs.** `gpt` was scored on 4 of 8 cases (Brier 0.3555) and
   ranked against 8-case scores. With its 4 missing answers filled by the
   population rate it scores 0.3716.
3. **Degenerate answers.** `claude` gave 1.0 on 6 of 8 cases (log loss 5.42).
   That looks like a parsing or prompting failure, not a forecast.

`manager-prior` is the per-arm train rate (treated 0.1514, control 0.1061),
which is the `arm_prior` baseline below.

Reproduce: `python intervention_eval.py audit results-2026-11-17.json`

## Natural-rate offline baselines (full test split, no API calls)

`python intervention_eval.py eval --out intervention-eval-natural-rate.json`

Train 29,885 cases, test 12,808 cases, visit rate 0.1288, 1,000 bootstrap
resamples, seed 0.

| arm | Brier | 95% CI | log loss | 95% CI |
|---|---|---|---|---|
| global_prior | 0.1122 | 0.1081–0.1165 | 0.3841 | 0.3734–0.395 |
| arm_prior | 0.1117 | 0.1075–0.1159 | 0.3819 | 0.3708–0.3927 |
| t_learner_logreg | 0.1088 | 0.1048–0.1128 | 0.3682 | 0.3578–0.3787 |

These are the bars Manager v1 and frontier models have to clear. Treatment
alone moves Brier by 0.0005; customer history (a per-arm logistic regression
on recency, spend, product lines, zip, newbie, channel) moves it by a
further 0.0029.

## Scoring paid arms fairly next time

- Draw cases with `natural_sample(rows, n, seed)`, not a balanced pick, and
  use enough cases for the CI to separate arms (hundreds, not 8).
- Score with `score_arm(preds, ys, fallback=prior)`, so a missing answer
  counts as the prior instead of disappearing.
- Report log loss next to Brier, and the CI.

Tests: `cd models/manager/api/bench && python3 -m unittest tests.test_intervention_eval`
