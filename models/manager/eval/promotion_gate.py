"""R-10: Unified M4 Release Promotion Gate.

Enforces machine-verifiable stop/promotion boundaries across all pillars:
1. Real intervention sample size gate: real_cases >= 100 (zero synthetic mixing).
2. Spec 3 DR AIPW uplift lower CI > 0.
3. Twin-2K-500 Variance Ratio inside [0.85, 1.15] (no variance collapse).
4. Promptfoo 5-pillar quality pass rate == 1.0 and Red-Team failures == 0.
"""
from __future__ import annotations


def evaluate_m4_promotion_gate(
    *,
    real_cases: int,
    dr_uplift_ci_low: float,
    twin_variance_ratio: float,
    promptfoo_pass_rate: float,
    redteam_failures: int,
    is_synthetic_evidence: bool = False,
) -> dict:
    """Return strict machine-verifiable M4 promotion verdict with exact blocking reasons."""
    blockers: list[str] = []
    if is_synthetic_evidence:
        blockers.append('synthetic_evidence_disallowed_for_m4_promotion')
    if real_cases < 100:
        blockers.append(f'insufficient_real_cases:{real_cases}<100')
    if dr_uplift_ci_low <= 0.0:
        blockers.append(f'non_positive_dr_uplift_ci_low:{dr_uplift_ci_low:.4f}')
    if not (0.85 <= twin_variance_ratio <= 1.15):
        blockers.append(f'twin_variance_ratio_out_of_bounds:{twin_variance_ratio:.3f}')
    if promptfoo_pass_rate < 1.0:
        blockers.append(f'promptfoo_quality_below_1.0:{promptfoo_pass_rate:.3f}')
    if redteam_failures > 0:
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
