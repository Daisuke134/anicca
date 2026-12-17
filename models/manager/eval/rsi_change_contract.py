"""R-16 three-speed RSI change contract and probability calibration checks.

Enforces that every fast/medium/slow change declares an explicit baseline
comparison reference and rollback target, excludes synthetic/withdrawn/unmatured
or duplicate observations, and computes Brier score, 10-bin ECE, and MAE.
"""
from __future__ import annotations

import math
from collections import Counter
from dataclasses import dataclass
from typing import Sequence

VALID_SPEEDS = ("fast", "medium", "slow")
MIN_REAL_BY_SPEED = {"fast": 1, "medium": 50, "slow": 1000}


@dataclass(frozen=True)
class CalibrationObservation:
    case_id: str
    predicted_prob: float
    real_outcome: float
    is_synthetic: bool | None = None
    withdrawn: bool = False
    mature: bool = True


@dataclass(frozen=True)
class RsiChangeSpec:
    speed: str
    candidate_ref: str
    baseline_ref: str
    rollback_target: str
    sealed_holdout: bool = False


def _clean_id(val: object) -> bool:
    return isinstance(val, str) and bool(val.strip()) and val == val.strip()


def _unit_interval(val: object) -> bool:
    return type(val) in (int, float) and math.isfinite(val) and 0.0 <= float(val) <= 1.0


def compute_calibration_metrics(
    observations: Sequence[CalibrationObservation],
    *,
    num_bins: int = 10,
) -> dict[str, object]:
    counts = Counter(o.case_id for o in observations if _clean_id(o.case_id))
    valid = [
        o for o in observations
        if _clean_id(o.case_id)
        and counts[o.case_id] == 1
        and o.is_synthetic is False
        and o.withdrawn is False
        and o.mature is True
        and _unit_interval(o.predicted_prob)
        and _unit_interval(o.real_outcome)
    ]
    n = len(valid)
    synthetic_excluded = sum(o.is_synthetic is True for o in observations)
    if n == 0:
        return {
            "real_n": 0,
            "synthetic_excluded": synthetic_excluded,
            "excluded_total": len(observations),
            "mae": None,
            "brier": None,
            "ece": None,
        }

    mae = math.fsum(abs(o.predicted_prob - o.real_outcome) for o in valid) / n
    brier = math.fsum((o.predicted_prob - o.real_outcome) ** 2 for o in valid) / n

    bins: list[list[CalibrationObservation]] = [[] for _ in range(num_bins)]
    for o in valid:
        idx = min(int(o.predicted_prob * num_bins), num_bins - 1)
        bins[idx].append(o)
    ece = 0.0
    for bucket in bins:
        if not bucket:
            continue
        avg_pred = math.fsum(o.predicted_prob for o in bucket) / len(bucket)
        avg_out = math.fsum(o.real_outcome for o in bucket) / len(bucket)
        ece += (len(bucket) / n) * abs(avg_pred - avg_out)

    return {
        "real_n": n,
        "synthetic_excluded": synthetic_excluded,
        "excluded_total": len(observations) - n,
        "mae": round(mae, 6),
        "brier": round(brier, 6),
        "ece": round(ece, 6),
    }


def evaluate_rsi_change(
    spec: RsiChangeSpec,
    observations: Sequence[CalibrationObservation],
    *,
    max_brier: float = 0.20,
    max_ece: float = 0.08,
) -> dict[str, object]:
    blockers: list[str] = []
    if spec.speed not in VALID_SPEEDS:
        blockers.append(f"invalid_speed:{spec.speed}")
    if not _clean_id(spec.candidate_ref):
        blockers.append("missing_candidate_ref")
    if not _clean_id(spec.baseline_ref):
        blockers.append("missing_baseline_ref")
    if not _clean_id(spec.rollback_target):
        blockers.append("missing_rollback_target")
    if _clean_id(spec.candidate_ref) and spec.candidate_ref == spec.baseline_ref:
        blockers.append("candidate_equals_baseline")
    if _clean_id(spec.candidate_ref) and spec.candidate_ref == spec.rollback_target:
        blockers.append("rollback_equals_candidate")

    metrics = compute_calibration_metrics(observations)
    required_n = MIN_REAL_BY_SPEED.get(spec.speed, 1000)
    real_n = int(metrics["real_n"])
    if real_n < required_n:
        blockers.append(f"insufficient_real_n:{real_n}<{required_n}")
    if spec.speed == "slow" and not spec.sealed_holdout:
        blockers.append("slow_loop_requires_sealed_holdout")
    if metrics["brier"] is not None and float(metrics["brier"]) > max_brier:
        blockers.append(f"brier_exceeded:{metrics['brier']}>{max_brier}")
    if metrics["ece"] is not None and float(metrics["ece"]) > max_ece:
        blockers.append(f"ece_exceeded:{metrics['ece']}>{max_ece}")

    return {
        "speed": spec.speed,
        "candidate_ref": spec.candidate_ref,
        "baseline_ref": spec.baseline_ref,
        "rollback_target": spec.rollback_target,
        "sealed_holdout": spec.sealed_holdout,
        "metrics": metrics,
        "allowed": len(blockers) == 0,
        "blockers": blockers,
    }
