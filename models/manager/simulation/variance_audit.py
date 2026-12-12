"""R-09: same-scale variance audit between AniccaWorld and a real randomized trial.

Why this exists
---------------
The R-09 gate asks whether AniccaWorld spreads outcomes the way real people do
(ratio in [0.85, 1.15]). The old audit compared the raw SD of AniccaWorld's
`benefit_delta` with a "human reference SD", but no real study measures
`benefit_delta`, so the two numbers were never on the same scale.

The scale-free quantity used in meta-analysis of variation is the variability
ratio of the treated arm to the control arm, VR = SD_treated / SD_control, and
its bias-corrected log, lnVR (Nakagawa et al. 2015, "Meta-analysis of
variation: ecological and evolutionary applications and beyond", Methods in
Ecology and Evolution 6:143-152):

    lnVR = ln(s_T / s_C) + 1 / (2 (n_T - 1)) - 1 / (2 (n_C - 1))
    Var(lnVR) = 1 / (2 (n_T - 1)) + 1 / (2 (n_C - 1))

VR has no units, so a simulated VR and a real-trial VR can be compared
directly whatever each outcome is measured in. The audit is

    ratio = VR_sim / VR_real,   passes iff 0.85 <= ratio <= 1.15

and it fails closed when either world has no control-arm spread (VR is then
undefined), when either arm is too small, or when no real source is named.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Sequence

AUDIT_LOW = 0.85
AUDIT_HIGH = 1.15


@dataclass(frozen=True)
class VariabilityRatio:
    n_treated: int
    n_control: int
    sd_treated: float
    sd_control: float
    vr: float | None  # None when the control arm has zero spread
    ln_vr: float | None
    ln_vr_var: float
    status: str  # "measured" | "degenerate_control_sd_zero" | "too_few_units"


@dataclass(frozen=True)
class SameScaleAudit:
    sim: VariabilityRatio
    real_vr: float | None
    real_source: str
    ratio: float | None
    passed: bool
    reason: str


def _sd(vals: Sequence[float]) -> float:
    n = len(vals)
    if n < 2:
        return 0.0
    m = sum(vals) / n
    return math.sqrt(sum((x - m) ** 2 for x in vals) / (n - 1))


def variability_ratio(treated: Sequence[float], control: Sequence[float]) -> VariabilityRatio:
    """lnVR of treated vs control (Nakagawa et al. 2015, bias-corrected)."""
    n_t, n_c = len(treated), len(control)
    if n_t < 2 or n_c < 2:
        return VariabilityRatio(n_t, n_c, _sd(treated), _sd(control), None, None, math.inf, "too_few_units")
    s_t, s_c = _sd(treated), _sd(control)
    var = 1.0 / (2 * (n_t - 1)) + 1.0 / (2 * (n_c - 1))
    if s_c <= 0.0 or s_t <= 0.0:
        return VariabilityRatio(n_t, n_c, s_t, s_c, None, None, var, "degenerate_control_sd_zero"
                                if s_c <= 0.0 else "degenerate_treated_sd_zero")
    ln_vr = math.log(s_t / s_c) + 1.0 / (2 * (n_t - 1)) - 1.0 / (2 * (n_c - 1))
    return VariabilityRatio(n_t, n_c, s_t, s_c, round(math.exp(ln_vr), 6), round(ln_vr, 6),
                            round(var, 8), "measured")


def same_scale_audit(
    sim_treated: Sequence[float],
    sim_control: Sequence[float],
    *,
    real_vr: float | None,
    real_source: str,
) -> SameScaleAudit:
    """Compare simulated VR with a real-trial VR; fail closed on anything unmeasured."""
    sim = variability_ratio(sim_treated, sim_control)
    if real_vr is None or real_vr <= 0 or not real_source.strip():
        return SameScaleAudit(sim, real_vr, real_source.strip() or "none", None, False,
                              "no real-trial VR with a named source")
    if sim.vr is None:
        return SameScaleAudit(sim, real_vr, real_source.strip(), None, False,
                              f"simulated VR undefined: {sim.status}")
    ratio = round(sim.vr / real_vr, 4)
    ok = AUDIT_LOW <= ratio <= AUDIT_HIGH
    return SameScaleAudit(sim, real_vr, real_source.strip(), ratio, ok,
                          "within [0.85, 1.15]" if ok else "outside [0.85, 1.15]")
