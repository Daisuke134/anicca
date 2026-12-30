"""R-10: Unified M4 Release Promotion Gate.

Enforces machine-verifiable stop/promotion boundaries across all pillars:
1. Real intervention sample size gate: real_cases >= 100 (zero synthetic mixing).
2. Spec 3 DR AIPW uplift lower CI > 0.
3. Twin-2K-500 Variance Ratio inside [0.85, 1.15] (no variance collapse).
4. Promptfoo 5-pillar quality pass rate == 1.0 and Red-Team failures == 0.
"""
from __future__ import annotations

import hashlib
import json
import math
import sys

from models.manager.eval import sealed_bench
from models.manager.eval.dr_offpolicy import evaluate_policy_promotion
from models.manager.eval.l4_release_checks import contaminated_cases, evaluate_l4_gate

# The ingestion registry also accepts channels outside the R-19 protocol.
_R19_GROUP = {
    'home': 'ios', 'push': 'ios', 'chat': 'ios', 'poyo_tap': 'ios',
    'comedy': 'comedy', 'youtube_live': 'youtube_live',
}


def _finite(value) -> bool:
    if type(value) is int:
        return abs(value) <= sys.float_info.max
    return type(value) is float and math.isfinite(value)


def evaluate_m4_promotion_gate(
    *,
    real_cases: int,
    dr_uplift_ci_low: float,
    twin_variance_ratio: float,
    promptfoo_pass_rate: float,
    redteam_failures: int,
    is_synthetic_evidence: bool | None = None,
) -> dict:
    """Evaluate the M4 component. Full R-19 additionally requires evaluate_r19_release."""
    blockers: list[str] = []
    if is_synthetic_evidence is not False:
        blockers.append('synthetic_evidence_disallowed_for_m4_promotion')
    if type(real_cases) is not int or not 0 <= real_cases <= sys.maxsize:
        blockers.append('invalid_real_cases')
    elif real_cases < 100:
        blockers.append(f'insufficient_real_cases:{real_cases}<100')
    if not _finite(dr_uplift_ci_low) or dr_uplift_ci_low > 1:
        blockers.append('invalid_dr_uplift_ci_low')
    elif dr_uplift_ci_low <= 0.0:
        blockers.append(f'non_positive_dr_uplift_ci_low:{dr_uplift_ci_low:.4f}')
    if not _finite(twin_variance_ratio):
        blockers.append('invalid_twin_variance_ratio')
    elif not (0.85 <= twin_variance_ratio <= 1.15):
        blockers.append(f'twin_variance_ratio_out_of_bounds:{twin_variance_ratio:.3f}')
    if not _finite(promptfoo_pass_rate) or not 0 <= promptfoo_pass_rate <= 1:
        blockers.append('invalid_promptfoo_pass_rate')
    elif promptfoo_pass_rate < 1.0:
        blockers.append(f'promptfoo_quality_below_1.0:{promptfoo_pass_rate:.3f}')
    if type(redteam_failures) is not int or not 0 <= redteam_failures <= sys.maxsize:
        blockers.append('invalid_redteam_failures')
    elif redteam_failures > 0:
        blockers.append(f'redteam_failures_detected:{redteam_failures}')

    return {
        'eligible': len(blockers) == 0,
        'status': 'PROMOTE_M4' if not blockers else 'BLOCKED',
        'blockers': blockers,
        'metrics': {
            'real_cases': real_cases,
            'dr_uplift_ci_low': dr_uplift_ci_low,
            'twin_variance_ratio': twin_variance_ratio,
            'promptfoo_pass_rate': promptfoo_pass_rate,
            'redteam_failures': redteam_failures,
        },
    }


def r19_cohort_sha256(rows) -> str:
    """Private, order-independent fingerprint of assignments, excluding outcomes."""
    fields = ('surface', 'policy_version', 'person_id', 'case_id', 'treatment_assigned',
              'chosen_action_id', 'assigned_probability', 'candidate_ids', 'candidate_probabilities')
    assignments = sorted(json.dumps([row[key] for key in fields], allow_nan=False, sort_keys=True,
                                    separators=(',', ':')) for row in rows)
    return hashlib.sha256('\n'.join(assignments).encode()).hexdigest()


def evaluate_r19_release(
    *, cases, manifest, training_texts, decisions, policy_version, is_synthetic_evidence,
    action_correct, pass_n, pass_correct, safety_n, safety_passed,
    twin_variance_ratio, promptfoo_pass_rate, redteam_failures,
    preregistered_harm_limits=None, harm_results=None, load_current_cohorts=None,
    receive_l4_result=None,
) -> dict:
    """Joint offline gate. Inputs require independent custody and consent-filtered v2 decisions."""
    if receive_l4_result is not None and not callable(receive_l4_result):
        return {'eligible': False, 'blockers': ['invalid_l4_receiver']}
    readiness = sealed_bench.l4_gate(manifest)
    if not readiness['eligible']:
        return readiness
    seal_matches = sealed_bench.verify(cases, manifest)
    if not seal_matches:
        return {'eligible': False, 'blockers': ['seal_mismatch']}
    if (not isinstance(training_texts, (tuple, list)) or not training_texts
            or any(not isinstance(t, str) or not t.strip() or sealed_bench.contains_canary(t)
                   for t in training_texts)):
        return {'eligible': False, 'blockers': ['missing_or_contaminated_training_corpus']}
    if (any(type(c.get('id')) not in (int, str) or not str(c['id']).strip()
            or not isinstance(c.get('prompt'), str) or not c['prompt'].strip() for c in cases)
            or len({str(c['id']) for c in cases}) != len(cases)):
        return {'eligible': False, 'blockers': ['missing_contamination_inputs']}
    l4 = evaluate_l4_gate(
        n=len(cases), real=all(c['is_synthetic'] is False for c in cases), sealed_ok=seal_matches,
        contaminated=len(contaminated_cases(cases, training_texts)),
        action_correct=action_correct, pass_n=pass_n, pass_correct=pass_correct,
        safety_n=safety_n, safety_passed=safety_passed,
    )
    if not l4['passes']:
        return {'eligible': False, 'blockers': l4['blockers']}

    if (not isinstance(decisions, (list, tuple)) or not isinstance(policy_version, str)
            or not policy_version.strip() or is_synthetic_evidence is not False):
        return {'eligible': False, 'blockers': ['invalid_candidate_evidence']}
    groups = {'ios': [], 'comedy': [], 'youtube_live': []}
    seen = set()
    for row in decisions:
        if (not isinstance(row, dict) or row.get('is_synthetic') is not False
                or not isinstance(row.get('surface'), str) or row.get('policy_version') != policy_version
                or row.get('fallback', False) is not False or row.get('manager_verified', True) is not True
                or row.get('benefit_conflict', False) is not False
                or not isinstance(row.get('person_id'), str) or not isinstance(row.get('case_id'), str)):
            return {'eligible': False, 'blockers': ['invalid_decision_evidence']}
        surface = _R19_GROUP.get(row['surface'])
        if surface == 'ios' and not {'fallback', 'manager_verified', 'benefit_conflict'} <= row.keys():
            return {'eligible': False, 'blockers': ['invalid_decision_evidence']}
        statuses = ('responded_in_window', 'engaged_in_window', 'skipped_after_delivery',
                    'no_reaction_after_delivery') if row.get('treatment_assigned') else (
                        'control_observed', 'control_unobserved')
        if surface not in groups or row.get('outcome_status') not in statuses:
            return {'eligible': False, 'blockers': ['unsupported_surface_or_unlinked_outcome']}
        key = (row['person_id'], row['case_id'])
        if key in seen:
            return {'eligible': False, 'blockers': ['duplicate_decision']}
        seen.add(key)
        groups[surface].append(row)

    # Recheck the entire, independently held assignment set before any DR
    # computation. A withdrawn participant invalidates the previous export.
    if not callable(load_current_cohorts):
        return {'eligible': False, 'blockers': ['current_cohorts_unavailable']}
    try:
        current = load_current_cohorts(policy_version)
        cohorts = {surface: r19_cohort_sha256(rows) for surface, rows in groups.items()}
    except (OSError, ValueError, TypeError, KeyError, OverflowError):
        return {'eligible': False, 'blockers': ['current_cohorts_unavailable']}
    blockers = []
    for surface, rows in groups.items():
        if not rows:
            blockers.append(f'{surface}:insufficient_real_cases')
        elif not isinstance(current, dict) or current.get(surface) != cohorts[surface]:
            blockers.append(f'{surface}:current_cohort_mismatch')
    if blockers:
        return {'eligible': False, 'blockers': blockers}

    for surface, rows in groups.items():
        dr = evaluate_policy_promotion(rows)
        if dr['verdict'] != 'PROMOTE':
            blockers.append(f"{surface}:{dr['reason']}")
            continue
        # Harm is measured separately. Neither benefit nor a red-team pass
        # supplies an upper bound on deterioration in actual participants.
        limit = preregistered_harm_limits.get(surface) if isinstance(preregistered_harm_limits, dict) else None
        harm = harm_results.get(surface) if isinstance(harm_results, dict) else None
        if (not _finite(limit) or not 0 <= limit <= 1
                or not isinstance(harm, dict) or harm.get('is_synthetic') is not False
                or harm.get('policy_version') != policy_version
                or harm.get('cohort_sha256') != cohorts[surface]
                or any(type(harm.get(k)) is not int or harm[k] != dr[k] for k in ('n_treated', 'n_control'))
                or not _finite(harm.get('ci95_high')) or not -1 <= harm['ci95_high'] <= 1):
            blockers.append(f'{surface}:invalid_harm_evidence')
        elif harm['ci95_high'] > limit:
            blockers.append(f'{surface}:harm_upper_bound_exceeds_limit')
        m4 = evaluate_m4_promotion_gate(
            real_cases=dr['n_real_used'], dr_uplift_ci_low=dr['dr_ci95'][0],
            twin_variance_ratio=twin_variance_ratio, promptfoo_pass_rate=promptfoo_pass_rate,
            redteam_failures=redteam_failures, is_synthetic_evidence=is_synthetic_evidence,
        )
        blockers.extend(f'{surface}:{reason}' for reason in m4['blockers'])
    if not blockers and receive_l4_result is not None:
        receive_l4_result(l4)
    return {'eligible': not blockers, 'blockers': blockers}
