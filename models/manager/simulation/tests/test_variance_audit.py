"""Structural tests for the R-09 same-scale variance audit (no human efficacy claims)."""
import math

import pytest

from models.manager.simulation.counterfactual_experiment_suite import (
    HEARTSTEPS_GLASS_D, HEARTSTEPS_VR, _control_and_direct_scores, calibrate_fluctuation_sd,
    run_calibrated_r09_audit, run_same_scale_direct_audit,
)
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


def test_uncalibrated_control_arm_has_no_spread():
    """Without person-level fluctuation the control arm is a constant, so VR is undefined."""
    audit = run_same_scale_direct_audit(200, 12, real_vr=0.9989, real_source="HeartSteps V1 lnVR")
    assert audit.sim.sd_control == 0.0
    assert audit.sim.status == "degenerate_control_sd_zero"
    assert audit.passed is False


def test_calibration_matches_real_effect_size():
    sd = calibrate_fluctuation_sd(HEARTSTEPS_GLASS_D, 1000, 12)
    ctrl, direct = _control_and_direct_scores(1000, 12, sd)
    m = lambda v: sum(v) / len(v)
    s_c = math.sqrt(sum((x - m(ctrl)) ** 2 for x in ctrl) / (len(ctrl) - 1))
    glass_d = (m(direct) - m(ctrl)) / s_c
    assert glass_d == pytest.approx(HEARTSTEPS_GLASS_D, rel=0.1)


def test_calibrated_world_passes_held_out_variance_ratio():
    sd, audit = run_calibrated_r09_audit(2000, 12)
    assert sd > 0 and audit.sim.status == "measured"
    assert audit.real_vr == HEARTSTEPS_VR
    assert 0.85 <= audit.ratio <= 1.15 and audit.passed is True


def test_fluctuation_is_paired_across_arms():
    ctrl0, _ = _control_and_direct_scores(50, 12, 0.0)
    ctrl1, direct1 = _control_and_direct_scores(50, 12, 1.0)
    _, direct0 = _control_and_direct_scores(50, 12, 0.0)
    diffs0 = [d - c for d, c in zip(direct0, ctrl0)]
    diffs1 = [d - c for d, c in zip(direct1, ctrl1)]
    assert diffs1 == pytest.approx(diffs0, abs=1e-5)
