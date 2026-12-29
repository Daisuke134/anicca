"""Doubly-Robust (AIPW) & IPW off-policy evaluator and autonomous promotion gate.

Consumes Spec-1 v2 exported cases and Spec-2 pre-delivery sim_predictions while strictly
enforcing RULE REAL-E2E-EVIDENCE (real vs. synthetic separation and min_real_cases >= 100).
"""
import math
import random

_ALLOWED_METRICS = {'proximal_engagement', 'participant_benefit'}


def _clip(value, low, high):
    return max(low, min(high, float(value)))


def _bootstrap_ci95(scores, people, n_resamples=1000, seed=12345):
    """Resample whole people and retain the original decision-weighted estimand."""
    clusters = {}
    for score, person in zip(scores, people):
        total, count = clusters.get(person, (0.0, 0))
        clusters[person] = total + score, count + 1
    groups = list(clusters.values())
    rng = random.Random(seed)
    means = []
    for _ in range(n_resamples):
        total, count = 0.0, 0
        for _ in groups:
            subtotal, size = rng.choice(groups)
            total += subtotal
            count += size
        means.append(total / count)
    means.sort()
    return (means[int(0.025 * n_resamples)], means[int(0.975 * n_resamples)])


def _extract_mu_hats(case):
    # The send regression must be fixed before assignment, including the
    # candidate draw. Using the realized candidate in one arm biases AIPW.
    preds = case.get('sim_predictions') or {}
    mu0 = float(preds.get('no_send', 0.0))
    probs = case.get('candidate_probabilities') or {}
    if probs and all(cid in preds for cid in probs):
        mu1 = sum(float(p) * float(preds[cid]) for cid, p in probs.items())
    else:
        cand_vals = [float(v) for k, v in preds.items() if k != 'no_send']
        mu1 = sum(cand_vals) / len(cand_vals) if cand_vals else mu0
    return mu0, mu1


def binary_aipw_contrast(case, y, treated, probability):
    """Send minus pass, given the probability of the observed binary arm."""
    mu0, mu1 = _extract_mu_hats(case)
    if treated:
        return (mu1 - mu0) + (y - mu1) / probability
    return (mu1 - mu0) - (y - mu0) / probability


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

    people = []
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


        if treated:
            n_treated += 1
            w = 1.0 / e1
            ipw_i = y / e1
        else:
            n_control += 1
            w = 1.0 / e0
            ipw_i = -y / e0
        dr_i = binary_aipw_contrast(case, y, treated, e1 if treated else e0)

        weights.append(w)
        ipw_scores.append(ipw_i)
        dr_scores.append(dr_i)
        # Standalone diagnostics may lack IDs. The gate below requires them.
        people.append(case.get('person_id', len(people)))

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
        'dr_ci95': _bootstrap_ci95(dr_scores, people, n_resamples=n_resamples, seed=seed),
        'ipw_ate': sum(ipw_scores) / n_used,
        'effective_sample_size': ess,
    }


def _unit_number(value):
    return type(value) in (int, float) and 0 <= value <= 1


def _supported_assignment(case, floor):
    """Validate fields used for inference on a consent-filtered v2 export."""
    p = case.get('assigned_probability')
    if not (case.get('schema_version') == 'v2'
            and case.get('policy_mode') == 'stochastic'
            and isinstance(case.get('treatment_assigned'), bool)
            and _unit_number(p) and floor <= p <= 1 - floor):
        return False
    for key in ('person_id', 'case_id'):
        value = case.get(key)
        if not isinstance(value, str) or not value.strip() or value != value.strip():
            return False

    ids = case.get('candidate_ids')
    probs = case.get('candidate_probabilities')
    if (not isinstance(ids, list) or not isinstance(probs, dict)
            or not all(isinstance(cid, str) and cid.strip() for cid in ids)
            or len(ids) != len(probs) or set(ids) != set(probs)
            or 'no_send' in probs
            or not all(_unit_number(p) for p in probs.values())
            or not math.isclose(sum(probs.values()), 1.0, abs_tol=1e-6)):
        return False
    chosen = case.get('chosen_action_id')
    if case['treatment_assigned']:
        if not isinstance(chosen, str) or probs.get(chosen, 0) <= 0:
            return False
    elif chosen != 'no_send':
        return False
    preds = case.get('sim_predictions')
    return preds is None or (isinstance(preds, dict)
                             and all(_unit_number(v) for v in preds.values()))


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
    if target_metric not in _ALLOWED_METRICS:
        raise ValueError(f'unsupported target_metric: {target_metric}')
    if not 0 < min_propensity <= 0.5 or not 0 <= min_uplift <= 1:
        raise ValueError('invalid propensity floor or uplift threshold')
    min_real_cases = max(100, min_real_cases)
    min_propensity = max(0.05, min_propensity)
    result = {
        'verdict': 'HOLD', 'reason': 'insufficient_real_cases',
        'target_metric': target_metric, 'min_real_cases': min_real_cases,
        'n_real_used': 0, 'n_synthetic_ignored': 0, 'n_unknown_provenance': 0,
        'n_people': 0, 'n_treated': 0, 'n_control': 0,
        'n_missing_treated': 0, 'n_missing_control': 0,
        'dr_ate': None, 'dr_ci95': (None, None), 'effective_sample_size': 0.0,
    }
    seen = set()
    observed = []
    people = {True: set(), False: set()}
    for case in cases:
        if case.get('is_synthetic') is not False:
            if case.get('is_synthetic') is True:
                result['n_synthetic_ignored'] += 1
            else:
                result['n_unknown_provenance'] += 1
            continue
        if not _supported_assignment(case, min_propensity):
            return {**result, 'reason': 'invalid_or_unsupported_assignment'}
        if case.get('outcome_status') == 'window_open':
            return {**result, 'reason': 'followup_window_open'}
        key = (case['person_id'], case['case_id'])
        if key in seen:
            return {**result, 'reason': 'duplicate_decision'}
        seen.add(key)
        treated = case['treatment_assigned']
        y = case.get(target_metric)
        if y is None:
            result['n_missing_treated' if treated else 'n_missing_control'] += 1
            continue
        if not _unit_number(y):
            return {**result, 'reason': 'invalid_outcome'}
        people[treated].add(case['person_id'])
        observed.append(case)

    result['n_real_used'] = len(observed)
    result['n_people'] = len(people[True] | people[False])
    result['n_treated'] = sum(c['treatment_assigned'] for c in observed)
    result['n_control'] = len(observed) - result['n_treated']
    if result['n_unknown_provenance']:
        return {**result, 'reason': 'unknown_provenance'}
    if target_metric != 'participant_benefit':
        return {**result, 'reason': 'engagement_diagnostic_only'}
    if len(observed) < min_real_cases:
        return result
    if min(map(len, people.values())) < 2:
        return {**result, 'reason': 'insufficient_arm_support'}
    if len(observed) != len(seen):
        return {**result, 'reason': 'incomplete_benefit_followup'}

    if n_resamples < 1000:
        return {**result, 'reason': 'insufficient_bootstrap_resamples'}
    est = estimate_binary_ate(
        observed, target_metric=target_metric, min_propensity=min_propensity,
        n_resamples=n_resamples, seed=seed,
    )
    result.update({k: est[k] for k in ('dr_ate', 'dr_ci95', 'effective_sample_size')})
    # Raw AIPW estimates can leave the feasible range in a finite sample.
    # Keep the point and interval visible for diagnosing assignment imbalance.
    if not abs(est['dr_ate']) <= 1.0 + 1e-9:
        return {**result, 'reason': 'implausible_benefit_uplift'}
    ci_low, ci_high = est['dr_ci95']
    if ci_low > min_uplift:
        return {**result, 'verdict': 'PROMOTE', 'reason': 'significant_positive_dr_uplift'}
    if ci_high < 0.0:
        return {**result, 'verdict': 'REJECT', 'reason': 'significant_negative_dr_uplift'}
    return {**result, 'reason': 'inconclusive_ci'}
