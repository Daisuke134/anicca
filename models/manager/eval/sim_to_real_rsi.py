"""R-16: Sim-to-Real Calibration Audit & 3-Speed Regularized RSI Gate.

Enforces strict separation between synthetic and real production records (requiring
`min_real_cases >= 50` before authorizing Medium/Slow RSI promotion) and bounds
trainer-sampler KL drift across Fast (prompt), Medium (LoRA), and Slow (L4) loops.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence


@dataclass(frozen=True)
class SimRealPair:
    case_id: str
    sim_pred: float
    real_outcome: float
    is_synthetic: bool = False


def audit_sim_to_real_and_rsi(
    pairs: Sequence[SimRealPair],
    *,
    kl_drift: float,
    max_kl_drift: float = 0.08,
    min_real_cases: int = 50,
    max_mae: float = 0.15,
) -> dict[str, object]:
    real_pairs = [p for p in pairs if not p.is_synthetic]
    synthetic_pairs = [p for p in pairs if p.is_synthetic]
    n_real = len(real_pairs)
    mae = (
        sum(abs(p.sim_pred - p.real_outcome) for p in real_pairs) / n_real
        if n_real > 0
        else None
    )
    drift_ok = 0.0 <= kl_drift <= max_kl_drift
    real_gate_ready = n_real >= min_real_cases and mae is not None and mae <= max_mae
    return {
        "real_cases": n_real,
        "synthetic_excluded": len(synthetic_pairs),
        "real_mae": round(mae, 4) if mae is not None else None,
        "kl_drift": round(kl_drift, 4),
        "drift_budget_ok": drift_ok,
        "fast_rsi_allowed": drift_ok,
        "medium_slow_rsi_allowed": bool(drift_ok and real_gate_ready),
        "blocker": None if real_gate_ready else f"need_at_least_{min_real_cases}_real_cases_have_{n_real}",
    }
