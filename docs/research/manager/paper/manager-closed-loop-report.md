# Manager closed-loop controls and the choice of comparison metric

**The scoring rule reverses the ranking of two simulated interventions.**
Across 2,000 matched worlds, a direct action scores 0.1515 and teaching
through an intermediary scores 0.1403 on the same recipient measure.
The latter rises to 0.2554 when the scoring rule also credits a propagation
signal. Keep recipient and network outcomes separate when choosing what
to evaluate with people.

This report covers the [closed-loop bridge](../../../../models/manager/rl/closed_loop_bridge.py)
and [AniccaWorld](../../../../models/manager/simulation/anicca_world.py) at
[`57517f4fe`](https://github.com/Daisuke134/anicca/tree/57517f4fe0d17f9f9853164db78d718249829d61).
Both experiments run locally without a model checkpoint, participant
records or network calls. They test how the software scores choices.
They provide no estimate of M4 accuracy, distribution reach or participant
benefit.

## Can the bridge represent a decision to stay silent?

The [environment](../../../../models/manager/rl/anicca_gym_env.py)
supplies three scripted conversations of four turns each. Japanese and
English each account for four turns. Spanish, French, German and Korean
each account for one. All three policies face the same 12 opportunities.
The reference policy uses explicit rules for pauses, focus time, conversational
context and direct mentions. It has no learned weights.

| Policy | Sends | Passes | Sum of environment rewards |
| --- | ---: | ---: | ---: |
| Reference rules | 4 | 8 | 9.166 |
| Always send | 12 | 0 | −30.660 |
| Always pass | 0 | 12 | 4.600 |

The environment rewards appropriate restraint and penalizes interruptions
and missed opportunities to help. The ranking shows that the rules exploit
these distinctions in the supplied scenarios. The scenarios also inform
the rule design, so this comparison cannot establish generalization.

All 36 decisions passed the taxonomy checks. Grouping by scenario and
turn yielded 12 groups of three rewards. None had identical rewards across
all policies. All 36 target outcomes remained unobserved. An app open
failed the target-behavior check for every record. The five Harbor tasks
passed both grader controls (empty solution scores zero, reference solution
scores one). No candidate answers were submitted. The control count must
stay separate from the number of answers graded.

## Why does the simulated winner change?

The [paired experiment](../../../../models/manager/simulation/counterfactual_experiment_suite.py)
uses seeds 0 through 1,999. Each seed creates identical starting conditions
for three independent copies of a 12-node graph. A central node connects
to 11 others with weight 0.75. Those 11 form a ring with weight 0.25.
Each copy takes one step at noon with the same target. The indirect arm
selects the node with the highest total outgoing weight. Both active arms seed the graph
with strength 0.85. Their labels and texts differ, but the one-step
scoring function ignores those differences. The choice of seed node
drives the recipient score difference here.

| Intervention | Recipient score | Additional credit in suite | Suite score |
| --- | ---: | ---: | ---: |
| Silence | 0.0200 | 0 | 0.0200 |
| Direct action | 0.1515 | 0 | 0.1515 |
| Teaching via intermediary | 0.1403 | 0.1151 | 0.2554 |

The recipient score is `benefit_delta`. In both active arms it equals
`0.20 × clamp(0.55 × receptive_prior + 0.45 × signal, 0, 1)` before
rounding. The indirect arm counts the same signal a second time by adding
`0.15 × indirect_propagated_signal`. The signal comes from one propagation
step at the target. The simulator never measures benefit in additional
people in this experiment.

| Paired difference, indirect minus direct | Mean | 95% simulation interval |
| --- | ---: | ---: |
| Suite score | +0.1039 | [+0.1032, +0.1048] |
| Recipient score | −0.0112 | [−0.0115, −0.0108] |

Each interval resamples the 2,000 paired differences with replacement
400 times using seed 20261211 and takes sorted means at zero-based
positions 10 and 390. The intervals capture variation across simulated
starting conditions. They exclude uncertainty in the equations, graph
structure and transfer to real people.

## What does the variance check establish?

Without fluctuations, the control score is constant and its standard
deviation is zero. The direct-to-control ratio of standard deviations
is undefined. The suite also lacks a human reference on the raw recipient
scale. Treat its zero sentinel as unmeasured.

The [scale-free check](../../../../models/manager/simulation/variance_audit.py)
uses two constants from the repository's
[reanalysis](https://github.com/Daisuke134/anicca/blob/57517f4fe0d17f9f9853164db78d718249829d61/products/manager/evals/heartsteps_v1_real_mrt.py#L183-L240)
of [HeartSteps V1](https://doi.org/10.1093/abm/kay067). This replay uses
the stored values without reprocessing study records. It sets the standard deviation
of shared additive noise to 2.6887 using a standardized mean difference
of 0.0489. The simulated ratio of standard deviations becomes 0.999899.
Dividing by the reference ratio of 0.9989 gives 1.0010, inside the specified
0.85–1.15 range.

This check is easy to satisfy when both arms receive the same large
fluctuation. Before adding it, the direct score has a standard deviation
of just 0.0127. Both reference statistics come from the same study, and
physical activity and relief from distress have different meanings.
Independent participant outcomes are still needed.

## Reproduce

Use a clean checkout at the revision above, Bash and Python 3.14
(tested with 3.14.7). Run from the repository root. These commands use
the standard library and the repository's existing scripts. They produce
aggregate output without exporting trajectories.

```bash
python3 -B -m models.manager.rl.closed_loop_bridge --json
python3 -B - <<'PY'
from collections import Counter
from models.manager.rl.closed_loop_bridge import (
    rollout_ontology_bound_group, verify_outcome_against_spec,
)

rows = rollout_ontology_bound_group()["records"]
assert len(rows) == 36
assert all(r["is_synthetic"] and r["target_outcome_verified"] is None for r in rows)
for row in rows:
    result = verify_outcome_against_spec(row["intervention_spec_key"], "app_open")
    assert not result["counts_as_success"]
print(Counter((r["policy_name"], r["action_kind"]) for r in rows))
print(Counter(r["locale"] for r in rows))
PY
python3 -B - <<'PY'
from random import Random
from statistics import fmean
from models.manager.simulation import counterfactual_experiment_suite as cf
from models.manager.simulation.anicca_world import InterventionAction

n = 2000
print(cf.run_crn_counterfactual_suite(n_seeds=n))
diffs, bonuses, raw = [], [], []
for seed in range(n):
    d, i = cf._build_world(seed), cf._build_world(seed)
    direct = d.step(InterventionAction(kind="action", channel="mobile_app",
        target_id="u_1", content="Take one slow breath and drop the next worry."))
    indirect = i.step(InterventionAction(kind="teaching", channel="mobile_app",
        target_id="u_1", catalyst_id=i.select_social_referent(),
        content="Share one calm grounding question with your group tonight."))
    raw.append(indirect.benefit_delta)
    diffs.append(indirect.benefit_delta - direct.benefit_delta)
    bonuses.append(0.15 * indirect.indirect_propagated_signal)
rng = Random(20261211)
samples = sorted(fmean(rng.choices(diffs, k=n)) for _ in range(400))
print(fmean(raw), fmean(bonuses), fmean(diffs), samples[10], samples[390])
print(cf.run_same_scale_direct_audit(n_seeds=n, real_vr=cf.HEARTSTEPS_VR,
                                    real_source=cf.HEARTSTEPS_SOURCE))
print(cf.run_calibrated_r09_audit(n_seeds=n))
PY
```

Run `python3 -B -m models.manager.release.release_gate --strict` separately
to check the [release manifest](../../../../models/manager/release/mof.json).
A successful replay of these experiments cannot satisfy the independent
evaluation, artifact integrity or data permission requirements.
