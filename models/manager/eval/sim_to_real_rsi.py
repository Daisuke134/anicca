"""R-16: Sim-to-Real Calibration Audit & 3-Speed Regularized RSI Gate.

Enforces strict separation between synthetic and real production records (requiring
`min_real_cases >= 50` unique real cases before authorizing Medium/Slow RSI promotion),
fails closed on non-finite values or out-of-budget KL drift, and reports exact blockers.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Sequence


@dataclass(frozen=True)
class SimRealPair:
    case_id: str
    sim_pred: float
    real_outcome: float
    is_synthetic: bool = False


def _is_finite_number(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def audit_sim_to_real_and_rsi(
    pairs: Sequence[SimRealPair],
    *,
    kl_drift: float,
    max_kl_drift: float = 0.08,
    min_real_cases: int = 50,
    max_mae: float = 0.15,
) -> dict[str, object]:
    synthetic_pairs = [p for p in pairs if p.is_synthetic]
    raw_real_pairs = [p for p in pairs if not p.is_synthetic]

    seen_case_ids: set[str] = set()
    real_pairs: list[SimRealPair] = []
    duplicate_real_cases_excluded = 0
    for p in raw_real_pairs:
        if p.case_id in seen_case_ids:
            duplicate_real_cases_excluded += 1
            continue
        seen_case_ids.add(p.case_id)
        real_pairs.append(p)

    n_real = len(real_pairs)
    blockers: list[str] = []

    has_non_finite_pair = any(
        not (_is_finite_number(p.sim_pred) and _is_finite_number(p.real_outcome))
        for p in real_pairs
    )
    if has_non_finite_pair:
        mae: float | None = None
        blockers.append("non_finite_real_pair_values")
    elif n_real > 0:
        mae = sum(abs(p.sim_pred - p.real_outcome) for p in real_pairs) / n_real
    else:
        mae = None

    if not _is_finite_number(kl_drift):
        drift_ok = False
        kl_drift_out: float | None = None
        blockers.append("invalid_kl_drift")
    else:
        kl_drift_out = round(float(kl_drift), 4)
        drift_ok = 0.0 <= float(kl_drift) <= max_kl_drift
        if not drift_ok:
            blockers.append("kl_drift_out_of_budget")

    if n_real < min_real_cases:
        blockers.append(f"need_at_least_{min_real_cases}_real_cases_have_{n_real}")
    elif mae is not None and mae > max_mae:
        blockers.append(f"real_mae_exceeds_max:{mae:.4f}>{max_mae:.4f}")

    real_gate_ready = (
        not has_non_finite_pair
        and n_real >= min_real_cases
        and mae is not None
        and mae <= max_mae
    )
    return {
        "real_cases": n_real,
        "synthetic_excluded": len(synthetic_pairs),
        "duplicate_real_cases_excluded": duplicate_real_cases_excluded,
        "real_mae": round(mae, 4) if mae is not None else None,
        "kl_drift": kl_drift_out,
        "drift_budget_ok": drift_ok,
        "fast_rsi_allowed": drift_ok,
        "medium_slow_rsi_allowed": bool(drift_ok and real_gate_ready),
        "blocker": blockers[0] if blockers else None,
        "blockers": blockers,
    }
