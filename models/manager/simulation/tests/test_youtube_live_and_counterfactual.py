"""TDD tests for R-08 (YouTubeLiveArena) and R-09 (CounterfactualExperimentSuite)."""
from models.manager.simulation.counterfactual_experiment_suite import run_crn_counterfactual_suite
from models.manager.simulation.youtube_live_arena import LiveChatWindow, YouTubeLiveArena


def test_youtube_live_arena_paired_ab_beats_always_pass_within_latency_budget():
    arena = YouTubeLiveArena(audience_size=6, latency_budget_ms=2000.0)
    windows = [
        LiveChatWindow("w1", 45.0, 0.72, 0.2, "今のボケ完璧すぎる", 780.0, should_intervene=True),
        LiveChatWindow("w2", 12.0, 0.80, 0.1, "不要な割り込み", 650.0, should_intervene=False),
        LiveChatWindow("w3", 60.0, 0.68, 0.3, "そこツッコミどころ", 1100.0, should_intervene=True),
        LiveChatWindow("w4", 30.0, 0.75, 0.2, "遅すぎた返答", 2900.0, should_intervene=True),
    ]
    summary = arena.run_paired_ab(windows)
    assert summary["n_windows"] == 4
    assert summary["is_synthetic"] is True
    assert summary["latency_violations"] == 0
    assert summary["paired_gain_over_pass"] > 0.0


def test_crn_counterfactual_suite_proves_indirect_catalyst_ripple_over_direct():
    res = run_crn_counterfactual_suite(n_seeds=24, n_nodes=10)
    assert res.n_seeds == 24
    assert res.is_synthetic is True
    assert res.mean_direct_benefit > res.mean_control_benefit
    assert res.mean_indirect_catalyst_benefit > res.mean_direct_benefit
    assert res.indirect_ci95_low > 0.0
    # No human reference is built in, so the variance audit is unmeasured.
    assert res.human_reference_source == "none"
    assert res.variance_ratio == 0.0
    assert res.variance_guardrail_passed is False


def test_variance_guardrail_fails_when_ratio_is_far_outside_band():
    # A human reference 100x tighter than the simulated spread puts the ratio far
    # above 1.15; the guardrail must fail instead of passing because sim_std > 0.
    res = run_crn_counterfactual_suite(n_seeds=24, n_nodes=10, human_reference_std=1e-6,
                                       human_reference_source="test fixture")
    assert res.variance_ratio > 1.15
    assert res.variance_guardrail_passed is False


def test_variance_guardrail_fails_without_a_human_reference():
    res = run_crn_counterfactual_suite(n_seeds=24, n_nodes=10, human_reference_std=0.0)
    assert res.variance_guardrail_passed is False


def test_variance_guardrail_matches_the_band_exactly():
    res = run_crn_counterfactual_suite(n_seeds=24, n_nodes=10)
    in_band = 0.85 <= res.variance_ratio <= 1.15
    assert res.variance_guardrail_passed is in_band


def test_a_human_reference_must_name_its_source():
    import pytest
    with pytest.raises(ValueError, match="human_reference_source"):
        run_crn_counterfactual_suite(n_seeds=4, n_nodes=6, human_reference_std=0.05)
    res = run_crn_counterfactual_suite(n_seeds=4, n_nodes=6, human_reference_std=0.05,
                                       human_reference_source="fixture")
    assert res.human_reference_source == "fixture"
