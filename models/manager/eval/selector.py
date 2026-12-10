"""Propensity-preserving causal intervention selector for closed-loop learning.

Selects candidate interventions from Spec-2 / Manager sim_predictions while enforcing
SIM-EVAL-SUITE.md §3.2 Rule 5 (action propensity clipped in [0.05, 0.95]) and emitting
Spec-1 v2 compatible decision payloads.
"""
import math
import random


def select_intervention(
    sim_predictions,
    candidate_ids,
    *,
    epsilon=0.10,
    p_send_bounds=(0.05, 0.95),
    temperature=0.25,
    rng=None,
):
    """Select an intervention stochastically with guaranteed propensity support."""
    if not candidate_ids:
        raise ValueError('candidate_ids must be non-empty')
    if not 0.0 < epsilon < 1.0:
        raise ValueError('epsilon must be in (0, 1)')
    low_p, high_p = float(p_send_bounds[0]), float(p_send_bounds[1])
    if not (0.0 < low_p < high_p < 1.0):
        raise ValueError('p_send_bounds must satisfy 0 < low < high < 1')
    if temperature <= 0.0:
        raise ValueError('temperature must be positive')

    rng = rng if rng is not None else random.Random()
    no_send_pred = float(sim_predictions.get('no_send', 0.0))
    uplifts = [float(sim_predictions[cid]) - no_send_pred for cid in candidate_ids]

    # Softmax over candidate uplifts mixed with uniform epsilon floor for full support
    max_u = max(uplifts)
    exps = [math.exp((u - max_u) / temperature) for u in uplifts]
    sum_exps = sum(exps)
    k = len(candidate_ids)
    raw_probs = [
        (1.0 - epsilon) * (e / sum_exps) + (epsilon / k)
        for e in exps
    ]
    norm = sum(raw_probs)
    candidate_probabilities = {
        cid: p / norm for cid, p in zip(candidate_ids, raw_probs)
    }

    # Expected uplift under the candidate policy mapped smoothly to p_send in [low_p, high_p]
    expected_cand_uplift = sum(
        candidate_probabilities[cid] * u for cid, u in zip(candidate_ids, uplifts)
    )
    raw_p_send = 1.0 / (1.0 + math.exp(-6.0 * expected_cand_uplift))
    p_send = max(low_p, min(high_p, raw_p_send))

    treatment_assigned = rng.random() < p_send
    if not treatment_assigned:
        return {
            'treatment_assigned': False,
            'assigned_probability': 1.0 - p_send,
            'policy_mode': 'stochastic',
            'candidate_ids': list(candidate_ids),
            'candidate_probabilities': candidate_probabilities,
            'chosen_action_id': 'no_send',
            'expected_uplift': expected_cand_uplift,
        }

    # Draw candidate according to candidate_probabilities
    u_draw = rng.random()
    cumulative = 0.0
    chosen = candidate_ids[-1]
    for cid in candidate_ids:
        cumulative += candidate_probabilities[cid]
        if u_draw <= cumulative:
            chosen = cid
            break

    return {
        'treatment_assigned': True,
        'assigned_probability': p_send,
        'policy_mode': 'stochastic',
        'candidate_ids': list(candidate_ids),
        'candidate_probabilities': candidate_probabilities,
        'chosen_action_id': chosen,
        'expected_uplift': float(sim_predictions[chosen]) - no_send_pred,
    }
