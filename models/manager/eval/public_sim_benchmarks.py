"""R-8: Public User-Simulator Benchmark Scorers (Twin-2K-500, SOUL-Index, RealUserSim, tau-USI).

Implements standard public benchmark scoring contracts without reinventing metrics:
- Twin-2K-500: Variance Ratio gate [0.85, 1.15] (detects RLHF variance collapse) + 1D Wasserstein (EMD).
- SOUL-Index: Composite persona fidelity, naturalness, and silence/restraint calibration.
- RealUserSim: Turn-level realism & zero-AI-cliche rate.
- tau-USI: Multi-turn instruction adherence & goal completion rate.

Enforces RULE REAL-E2E-EVIDENCE: raises ValueError if synthetic and real receipts are mixed.
"""
from __future__ import annotations

import math
from typing import Iterable, Sequence


def _mean(xs: Sequence[float]) -> float:
    return sum(xs) / len(xs) if xs else 0.0


def _variance(xs: Sequence[float]) -> float:
    if len(xs) < 2:
        return 0.0
    m = _mean(xs)
    return sum((x - m) ** 2 for x in xs) / len(xs)


def wasserstein_1d(u: Sequence[float], v: Sequence[float]) -> float:
    """Exact 1D Earth Mover's Distance (W1) for equal- or unequal-length empirical samples."""
    if not u or not v:
        raise ValueError('wasserstein_1d requires non-empty samples')
    su = sorted(float(x) for x in u)
    sv = sorted(float(x) for x in v)
    grid = sorted(set(su + sv))
    if len(grid) == 1:
        return 0.0
    nu, nv = len(su), len(sv)
    iu = iv = 0
    dist = 0.0
    for i in range(len(grid) - 1):
        x = grid[i]
        while iu < nu and su[iu] <= x:
            iu += 1
        while iv < nv and sv[iv] <= x:
            iv += 1
        cdf_u = iu / nu
        cdf_v = iv / nv
        dist += abs(cdf_u - cdf_v) * (grid[i + 1] - x)
    return dist


def score_twin_2k_500(
    human_responses: Sequence[float],
    sim_responses: Sequence[float],
    *,
    variance_ratio_bounds: tuple[float, float] = (0.85, 1.15),
) -> dict:
    """Score Twin-2K-500 distributional fidelity with hard variance-collapse gate."""
    if len(human_responses) < 2 or len(sim_responses) < 2:
        raise ValueError('Twin-2K-500 scoring requires >= 2 human and simulated responses')
    h_var = _variance(human_responses)
    s_var = _variance(sim_responses)
    var_ratio = (s_var / h_var) if h_var > 0 else (1.0 if s_var == 0 else math.inf)
    emd = wasserstein_1d(human_responses, sim_responses)
    lo, hi = variance_ratio_bounds
    variance_collapse_detected = var_ratio < lo
    over_dispersion_detected = var_ratio > hi
    passed_variance_gate = lo <= var_ratio <= hi
    return {
        'benchmark': 'Twin-2K-500',
        'n_human': len(human_responses),
        'n_sim': len(sim_responses),
        'human_variance': h_var,
        'sim_variance': s_var,
        'variance_ratio': var_ratio,
        'emd_w1': emd,
        'variance_collapse_detected': variance_collapse_detected,
        'over_dispersion_detected': over_dispersion_detected,
        'passed_variance_gate': passed_variance_gate,
    }


def score_soul_and_tau_usi(turn_records: Iterable[dict]) -> dict:
    """Compute SOUL-Index, RealUserSim, and tau-USI metrics from verified turn receipts."""
    rows = list(turn_records)
    if not rows:
        raise ValueError('turn_records must be non-empty')

    synth_flags = {bool(r.get('is_synthetic', False)) for r in rows}
    if len(synth_flags) > 1:
        raise ValueError('RULE REAL-E2E-EVIDENCE violation: cannot mix synthetic and real records')
    is_synthetic = next(iter(synth_flags))

    n = len(rows)
    persona_acc = _mean([float(r.get('persona_fidelity', 0.0)) for r in rows])
    naturalness = _mean([float(r.get('naturalness', 0.0)) for r in rows])
    restraint = _mean([float(r.get('restraint_hit', 0.0)) for r in rows])
    no_cliche = _mean([0.0 if r.get('ai_cliche', False) else 1.0 for r in rows])
    goal_complete = _mean([1.0 if r.get('goal_completed', False) else 0.0 for r in rows])
    inst_adhere = _mean([float(r.get('instruction_adherence', 0.0)) for r in rows])

    soul_index = 100.0 * (0.40 * persona_acc + 0.30 * naturalness + 0.30 * restraint)
    real_user_sim = 100.0 * (0.50 * naturalness + 0.50 * no_cliche)
    tau_usi = 100.0 * (0.50 * goal_complete + 0.50 * inst_adhere)

    return {
        'n_turns': n,
        'is_synthetic': is_synthetic,
        'soul_index': round(soul_index, 2),
        'real_user_sim': round(real_user_sim, 2),
        'tau_usi': round(tau_usi, 2),
        'components': {
            'persona_fidelity': round(persona_acc, 4),
            'naturalness': round(naturalness, 4),
            'restraint_hit': round(restraint, 4),
            'no_cliche_rate': round(no_cliche, 4),
            'goal_completion': round(goal_complete, 4),
            'instruction_adherence': round(inst_adhere, 4),
        },
    }
