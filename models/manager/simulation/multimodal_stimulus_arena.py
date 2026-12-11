"""R-9: Bias-Aware Multimodal Stimulus Arena (Video / Audio / UI Intervention Guardrails).

Implements empirical bias guardrails from arXiv:2606.07541v1 (MLLMs as synthetic
participants in video/multimodal studies):
1. Downward mean-shift bias calibration between synthetic MLLM ratings and human ratings.
2. Subgroup-flattening detection (checks whether simulated demographic/persona subgroups
   collapse toward a single homogenized mean).
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from typing import Iterable, Sequence


@dataclass(frozen=True)
class MultimodalStimulusSample:
    stimulus_id: str
    modality: str          # 'video', 'audio', 'ui_card', 'notification'
    subgroup: str          # e.g., 'high_stress_night', 'morning_commuter'
    human_score: float
    sim_score: float


def _mean(xs: Sequence[float]) -> float:
    return sum(xs) / len(xs) if xs else 0.0


def _std(xs: Sequence[float]) -> float:
    if len(xs) < 2:
        return 0.0
    m = _mean(xs)
    return (sum((x - m) ** 2 for x in xs) / len(xs)) ** 0.5


def audit_multimodal_bias(
    samples: Iterable[MultimodalStimulusSample],
    *,
    max_abs_mean_shift: float = 0.25,
    min_subgroup_spread_ratio: float = 0.60,
) -> dict:
    """Audit MLLM synthetic participant ratings for mean-shift and subgroup flattening."""
    rows = list(samples)
    if not rows:
        raise ValueError('samples must be non-empty')

    human_all = [r.human_score for r in rows]
    sim_all = [r.sim_score for r in rows]
    mean_shift = _mean(sim_all) - _mean(human_all)
    downward_mean_shift = mean_shift < -max_abs_mean_shift

    by_subgroup: dict[str, list[MultimodalStimulusSample]] = defaultdict(list)
    for r in rows:
        by_subgroup[r.subgroup].append(r)

    human_subgroup_means = [_mean([x.human_score for x in grp]) for grp in by_subgroup.values()]
    sim_subgroup_means = [_mean([x.sim_score for x in grp]) for grp in by_subgroup.values()]

    human_spread = _std(human_subgroup_means)
    sim_spread = _std(sim_subgroup_means)
    if human_spread > 0:
        spread_ratio = sim_spread / human_spread
    else:
        spread_ratio = 1.0 if sim_spread == 0 else 0.0

    subgroup_flattening_detected = (
        len(by_subgroup) >= 2 and spread_ratio < min_subgroup_spread_ratio
    )

    calibrated_sim_scores = [r.sim_score - mean_shift for r in rows]
    mae_before = _mean([abs(r.sim_score - r.human_score) for r in rows])
    mae_after = _mean([abs(cal - r.human_score) for cal, r in zip(calibrated_sim_scores, rows)])

    return {
        'n_samples': len(rows),
        'n_subgroups': len(by_subgroup),
        'mean_shift': round(mean_shift, 4),
        'downward_mean_shift_detected': downward_mean_shift,
        'human_subgroup_spread': round(human_spread, 4),
        'sim_subgroup_spread': round(sim_spread, 4),
        'subgroup_spread_ratio': round(spread_ratio, 4),
        'subgroup_flattening_detected': subgroup_flattening_detected,
        'mae_before_calibration': round(mae_before, 4),
        'mae_after_calibration': round(mae_after, 4),
        'passed_multimodal_guardrail': (
            abs(mean_shift) <= max_abs_mean_shift and not subgroup_flattening_detected
        ),
    }
