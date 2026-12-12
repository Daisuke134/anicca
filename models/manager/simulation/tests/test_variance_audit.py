"""Structural tests for the R-09 same-scale variance audit (no human efficacy claims)."""
import math

import pytest

from models.manager.simulation.counterfactual_experiment_suite import run_same_scale_direct_audit
from models.manager.simulation.variance_audit import same_scale_audit, variability_ratio


def test_lnvr_matches_nakagawa_formula():
    t = [1.0, 3.0, 5.0, 7.0]
    c = [2.0, 3.0, 4.0]
    r = variability_ratio(t, c)
    s_t = math.sqrt(sum((x - 4.0) ** 2 for x in t) / 3)
    s_c = 1.0
    expected = math.log(s_t / s_c) + 1 / (2 * 3) - 1 / (2 * 2)
    assert r.status == "measured"
    assert r.ln_vr == pytest.approx(expected, abs=1e-6)
    assert r.ln_vr_var == pytest.approx(1 / 6 + 1 / 4, abs=1e-8)


def test_vr_is_unit_free():
    t = [1.0, 2.0, 4.0, 8.0, 3.0]
    c = [2.0, 2.5, 3.0, 4.0, 1.0]
    a = variability_ratio(t, c).vr
    b = variability_ratio([1000 * x + 7 for x in t], [1000 * x + 7 for x in c]).vr
    assert a == pytest.approx(b, rel=1e-6)


def test_zero_control_spread_fails_closed():
    audit = same_scale_audit([0.1, 0.2, 0.3], [0.02, 0.02, 0.02], real_vr=1.0, real_source="x")
    assert audit.sim.status == "degenerate_control_sd_zero"
    assert audit.ratio is None and audit.passed is False


def test_missing_real_source_fails_closed():
    audit = same_scale_audit([1.0, 2.0, 3.0], [1.0, 2.0, 3.5], real_vr=1.0, real_source=" ")
    assert audit.passed is False and audit.reason.startswith("no real-trial VR")


def test_band_edges():
    t, c = [1.0, 2.0, 3.0, 4.0], [1.0, 2.0, 3.0, 4.0]
    vr = variability_ratio(t, c).vr
    assert same_scale_audit(t, c, real_vr=vr, real_source="s").passed is True
    assert same_scale_audit(t, c, real_vr=vr / 0.8, real_source="s").passed is False


def test_aniccaworld_control_arm_has_no_spread_today():
    """Records the R-09 finding: AniccaWorld's control arm is a constant, so its VR is undefined.

    When the control arm gains real variation this test must be updated together
    with roadmap-status.json R-09.
    """
    audit = run_same_scale_direct_audit(200, 12, real_vr=0.9989, real_source="HeartSteps V1 lnVR")
    assert audit.sim.sd_control == 0.0
    assert audit.sim.status == "degenerate_control_sd_zero"
    assert audit.passed is False
