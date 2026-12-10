"""Doubly-Robust (AIPW) & IPW off-policy evaluator and autonomous promotion gate.

Consumes Spec-1 v2 exported cases and Spec-2 pre-delivery sim_predictions while strictly
enforcing RULE REAL-E2E-EVIDENCE (real vs. synthetic separation and min_real_cases >= 100).
"""
import math
import random

_ALLOWED_METRICS = {'proximal_engagement', 'participant_benefit'}


def _clip(value, low, high):
    return max(low, min(high, float(value)))


def _bootstrap_ci95(scores, n_resamples=1000, seed=12345):
    if not scores:
        return (0.0, 0.0)
    rng = random.Random(seed)
    n = len(scores)
    means = []
    for _ in range(n_resamples):
        means.append(sum(scores[rng.randrange(n)] for _ in range(n)) / n)
    means.sort()
    return (means[int(0.025 * n_resamples)], means[int(0.975 * n_resamples)])


def _extract_mu_hats(case):
    preds = case.get('sim_predictions') or {}
    mu0 = float(preds.get('no_send', 0.0))
    if case.get('treatment_assigned'):
        chosen = case.get('chosen_action_id')
        if chosen in preds:
            mu1 = float(preds[chosen])
        else:
            cand_vals = [float(v) for k, v in preds.items() if k != 'no_send']
            mu1 = sum(cand_vals) / len(cand_vals) if cand_vals else mu0
    else:
        cand_probs = case.get('candidate_probabilities') or {}
        if cand_probs and all(cid in preds for cid in cand_probs):
            mu1 = sum(float(p) * float(preds[cid]) for cid, p in cand_probs.items())
        else:
            cand_vals = [float(v) for k, v in preds.items() if k != 'no_send']
            mu1 = sum(cand_vals) / len(cand_vals) if cand_vals else mu0
    return mu0, mu1


def estimate_binary_ate(
    cases,
    *,
    target_metric='participant_benefit',
    min_propensity=0.05,
    n_resamples=1000,
    seed=12345,
):
    """Estimate send vs. no-send ATE via IPW and Doubly-Robust (AIPW) estimators."""
    if target_metric not in _ALLOWED_METRICS:
        raise ValueError(f'unsupported target_metric: {target_metric}')

    dr_scores = []
    ipw_scores = []
    weights = []
    n_treated = 0
    n_control = 0
    n_skipped_unobserved = 0

    for case in cases:
        y = case.get(target_metric)
        if y is None or isinstance(y, bool) or not isinstance(y, (int, float)) or not math.isfinite(y):
            n_skipped_unobserved += 1
            continue
        y = float(y)

        treated = bool(case['treatment_assigned'])
        assigned_p = float(case['assigned_probability'])
        e1 = assigned_p if treated else (1.0 - assigned_p)
        e1 = _clip(e1, min_propensity, 1.0 - min_propensity)
        e0 = 1.0 - e1

        mu0, mu1 = _extract_mu_hats(case)

        if treated:
            n_treated += 1
            w = 1.0 / e1
            ipw_i = y / e1
            dr_i = (mu1 - mu0) + (y - mu1) / e1
        else:
            n_control += 1
            w = 1.0 / e0
            ipw_i = -y / e0
            dr_i = (mu1 - mu0) - (y - mu0) / e0

        weights.append(w)
        ipw_scores.append(ipw_i)
        dr_scores.append(dr_i)

    n_used = len(dr_scores)
    if n_used == 0:
        return {
            'target_metric': target_metric,
            'n_used': 0,
            'n_treated': 0,
            'n_control': 0,
            'n_skipped_unobserved': n_skipped_unobserved,
            'dr_ate': None,
            'dr_ci95': (None, None),
            'ipw_ate': None,
            'effective_sample_size': 0.0,
        }

    sum_w = sum(weights)
    sum_w2 = sum(w * w for w in weights)
    ess = (sum_w * sum_w) / sum_w2 if sum_w2 > 0.0 else 0.0

    return {
        'target_metric': target_metric,
        'n_used': n_used,
        'n_treated': n_treated,
        'n_control': n_control,
        'n_skipped_unobserved': n_skipped_unobserved,
        'dr_ate': sum(dr_scores) / n_used,
        'dr_ci95': _bootstrap_ci95(dr_scores, n_resamples=n_resamples, seed=seed),
        'ipw_ate': sum(ipw_scores) / n_used,
        'effective_sample_size': ess,
    }


def evaluate_policy_promotion(
    cases,
    *,
    target_metric='participant_benefit',
    min_real_cases=100,
    min_uplift=0.0,
    min_propensity=0.05,
    n_resamples=1000,
    seed=12345,
):
    """Autonomous promotion gate enforcing RULE REAL-E2E-EVIDENCE (#9562)."""
    real_cases = [c for c in cases if not c.get('is_synthetic', False)]
    n_synthetic_ignored = len(cases) - len(real_cases)

    est = estimate_binary_ate(
        real_cases,
        target_metric=target_metric,
        min_propensity=min_propensity,
        n_resamples=n_resamples,
        seed=seed,
    )
    n_real_used = est['n_used']

    if n_real_used < min_real_cases:
        return {
            'verdict': 'HOLD',
            'reason': 'insufficient_real_cases',
            'target_metric': target_metric,
            'min_real_cases': min_real_cases,
            'n_real_used': n_real_used,
            'n_synthetic_ignored': n_synthetic_ignored,
            'dr_ate': est['dr_ate'],
            'dr_ci95': est['dr_ci95'],
            'effective_sample_size': est['effective_sample_size'],
        }

    ci_low, ci_high = est['dr_ci95']
    if ci_low > min_uplift:
        verdict, reason = 'PROMOTE', 'significant_positive_dr_uplift'
    elif ci_high < 0.0:
        verdict, reason = 'REJECT', 'significant_negative_dr_uplift'
    else:
        verdict, reason = 'HOLD', 'inconclusive_ci'

    return {
        'verdict': verdict,
        'reason': reason,
        'target_metric': target_metric,
        'min_real_cases': min_real_cases,
        'n_real_used': n_real_used,
        'n_synthetic_ignored': n_synthetic_ignored,
        'dr_ate': est['dr_ate'],
        'dr_ci95': est['dr_ci95'],
        'effective_sample_size': est['effective_sample_size'],
    }
