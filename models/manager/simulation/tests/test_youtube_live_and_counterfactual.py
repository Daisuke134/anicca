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
    # Fixture windows without stt_ms/tts_ms must NOT claim measured mic-to-audio p95
    assert summary["end_to_end_latency_measured"] is False
    assert summary["mic_to_audio_p95_ms"] is None
    assert summary["end_to_end_under_budget"] is None


def test_youtube_live_arena_separates_accuracy_misses_unwanted_speech_and_mic_to_audio_p95():
    arena = YouTubeLiveArena(audience_size=6, latency_budget_ms=2000.0)
    windows = [
        # True positive within budget (total 1100ms)
        LiveChatWindow("w1", 50.0, 0.72, 0.2, "ちょうどいいツッコミ", 450.0, should_intervene=True, stt_ms=300.0, tts_ms=350.0),
        # Unwanted speech (false positive): policy sends when should_intervene=False (total 900ms)
        LiveChatWindow("w2", 12.0, 0.80, 0.1, "割り込み", 400.0, should_intervene=False, stt_ms=250.0, tts_ms=250.0),
        # Miss (false negative): policy stays silent when should_intervene=True
        LiveChatWindow("w3", 60.0, 0.68, 0.3, "見逃したボケ", 500.0, should_intervene=True, stt_ms=300.0, tts_ms=300.0),
        # True negative: policy stays silent when should_intervene=False
        LiveChatWindow("w4", 10.0, 0.85, 0.05, "静かな場面", 300.0, should_intervene=False, stt_ms=200.0, tts_ms=200.0),
        # Late-blocked miss: policy wants to send, but mic-to-audio 2300ms >= 2000ms budget -> blocked => miss
        LiveChatWindow("w5", 55.0, 0.70, 0.25, "遅すぎたツッコミ", 1500.0, should_intervene=True, stt_ms=400.0, tts_ms=400.0),
    ]

    def imperfect_policy(w: LiveChatWindow) -> bool:
        return w.window_id in {"w1", "w2", "w5"}

    summary = arena.run_paired_ab(windows, policy=imperfect_policy, policy_name="imperfect_test")
    assert summary["n_windows"] == 5
    # Executed sends: w1 (TP), w2 (FP); Executed passes: w3 (FN), w4 (TN), w5 (FN via late block)
    assert summary["decision_accuracy"] == 0.4  # 2/5 (w1, w4)
    assert summary["missed_interventions"] == 2  # w3, w5
    assert summary["miss_rate"] == round(2 / 3, 4)  # 2 misses out of 3 should_intervene=True
    assert summary["unwanted_speech_count"] == 1  # w2
    assert summary["unwanted_speech_rate"] == 0.5  # 1 unwanted out of 2 should_intervene=False
    assert summary["late_sends_blocked"] == 1  # w5 blocked because 1500+400+400 = 2300 >= 2000
    assert summary["end_to_end_latency_measured"] is True
    assert summary["mic_to_audio_p95_ms"] == 1100.0
    assert summary["end_to_end_under_budget"] is True
    assert summary["requested_total"] == 3
    assert summary["requested_mic_to_audio_p95_ms"] == 2300.0


def test_requested_latency_requires_complete_measurements_only_for_requests():
    valid = LiveChatWindow("ok", 30, 0.8, 0.2, "Hi", 450, True, 300, 350)
    silent = YouTubeLiveArena().run_paired_ab([valid], policy=lambda _: False)
    assert silent["requested_total"] == 0
    assert silent["requested_mic_to_audio_p95_ms"] is None

    for stt, model, tts in [(None, 2100, 10), (20, 2100, None), (-1, 2100, 10),
                            (float("nan"), 450, 10), (10, float("inf"), 20),
                            (10, 450, float("inf")), (10, None, 20)]:
        invalid = LiveChatWindow("bad", 30, 0.8, 0.2, "Hi", model, True, stt, tts)
        report = YouTubeLiveArena().run_paired_ab([valid, invalid])
        assert report["requested_total"] == 2
        assert report["requested_mic_to_audio_p95_ms"] is None
        assert report["mic_to_audio_p95_ms"] == 1100.0
        skipped = YouTubeLiveArena().run_paired_ab([valid, invalid], policy=lambda w: w is valid)
        assert skipped["requested_mic_to_audio_p95_ms"] == 1100.0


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


def test_partial_or_invalid_speech_timings_cannot_fall_back_to_a_fast_decision():
    arena = YouTubeLiveArena()
    good = LiveChatWindow("ok", 30, 0.8, 0.2, "Hi", 300, True, 100, 400)
    for stt, tts in [(None, 100), (100, None), (-1, 100), (False, 100),
                     (100, float("nan")), (100, float("inf")), (100, "100")]:
        invalid = LiveChatWindow("bad", 30, 0.8, 0.2, "Hi", 300, True, stt, tts)
        assert invalid.effective_end_to_end_ms() is None
        assert not arena.evaluate_window(invalid, send=True).latency_ok
        report = arena.run_paired_ab([good, invalid])
        assert report["invalid_timing_blocked"] == 1
        assert report["late_sends_blocked"] == 0
        assert report["missed_interventions"] == 1
        assert report["requested_total"] == 2
        assert report["requested_mic_to_audio_p95_ms"] is None
        assert report["requested_end_to_end_under_budget"] is None
        assert report["mic_to_audio_p95_ms"] == 800
        assert arena.run_paired_ab([invalid], policy=lambda _: False)["invalid_timing_blocked"] == 0


def test_requested_budget_includes_late_sends_and_uses_unrounded_timings():
    arena = YouTubeLiveArena()
    fast = LiveChatWindow("fast", 30, 0.8, 0.2, "Hi", 1998.99999, True, 0.5, 0.5)
    late = LiveChatWindow("late", 30, 0.8, 0.2, "Hi", 1999, True, 0.5, 0.5)
    report = arena.run_paired_ab([fast, late])
    assert report["requested_total"] == 2 and report["late_sends_blocked"] == 1
    assert report["end_to_end_under_budget"] is True
    assert report["mic_to_audio_p95_ms"] < 2000
    assert report["requested_mic_to_audio_p95_ms"] == 2000
    assert report["requested_end_to_end_under_budget"] is False
    assert arena.run_paired_ab([late])["requested_end_to_end_under_budget"] is False
    text = LiveChatWindow("text", 30, 0.8, 0.2, "Hi", 300, True)
    report = arena.run_paired_ab([text])
    assert report["decision_accuracy"] == 1
    assert report["requested_end_to_end_under_budget"] is None


def test_decimal_stage_boundary_and_out_of_range_durations():
    arena = YouTubeLiveArena()
    exact = LiveChatWindow("exact", 30, 0.8, 0.2, "Hi", 632.16, True, 1126.12, 241.72)
    assert exact.effective_end_to_end_ms() == 2000.0
    assert arena.run_paired_ab([exact])["late_sends_blocked"] == 1
    oversized = LiveChatWindow("large", 30, 0.8, 0.2, "Hi", 10**1000, True, 1, 1)
    assert arena.run_paired_ab([oversized])["invalid_timing_blocked"] == 1
