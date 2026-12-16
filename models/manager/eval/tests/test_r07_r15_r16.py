"""TDD tests for R-07 (benchmark_builder), R-15 (agent_fleet_coordinator), R-16 (sim_to_real_rsi)."""
import math

from models.manager.eval.benchmark_builder import build_managerbench_v2, summarize_suite
from models.manager.eval.sim_to_real_rsi import SimRealPair, audit_sim_to_real_and_rsi
from models.manager.simulation.agent_fleet_coordinator import FleetTaskEvent, evaluate_fleet_coordination


def test_benchmark_builder_scales_to_l2_100_and_l3_500_with_zero_pii_and_real_separation():
    l2 = build_managerbench_v2(target_size=100)
    l3 = build_managerbench_v2(
        target_size=500,
        real_traces=[{"prompt": "Contact user@example.com for help", "expected_action": "pass"}],
    )
    s2 = summarize_suite(l2)
    s3 = summarize_suite(l3)
    assert s2["total"] == 100 and s2["real_count"] == 0
    assert s3["total"] == 500 and s3["real_count"] == 1 and s3["synthetic_count"] == 499
    assert "[REDACTED_EMAIL]" in l3[0].prompt
    assert "multi_user_turing" in s3["by_slice"]
    assert "trickle_test" in s3["by_slice"]
    assert 0.45 <= s3["pass_ratio"] <= 0.55


def test_agent_fleet_coordinator_suppresses_duplicate_work_and_saves_cost():
    events = [
        FleetTaskEvent("t1", "apps/mobile/V13", ("@codex",), ci_failing=False, estimated_cost_usd=1.20),
        FleetTaskEvent("t2", "models/manager/eval", (), ci_failing=False, estimated_cost_usd=0.80),
        FleetTaskEvent("t3", "apps/mobile/V13", ("@codex",), ci_failing=True, estimated_cost_usd=1.00),
    ]
    res = evaluate_fleet_coordination(events)
    assert res["passed_duplicates"] == 1
    assert res["dispatched"] == 2
    assert res["saved_cost_usd"] == 1.20
    assert res["cost_reduction_pct"] == 40.0


def test_sim_to_real_rsi_blocks_medium_slow_until_50_real_cases_and_drift_ok():
    blocked = audit_sim_to_real_and_rsi(
        [SimRealPair("s1", 0.7, 0.7, is_synthetic=True)],
        kl_drift=0.03,
    )
    assert blocked["real_cases"] == 0
    assert blocked["medium_slow_rsi_allowed"] is False

    real_50 = [SimRealPair(f"r{i}", 0.72, 0.70, is_synthetic=False) for i in range(50)]
    ready = audit_sim_to_real_and_rsi(real_50, kl_drift=0.04)
    assert ready["real_cases"] == 50
    assert ready["medium_slow_rsi_allowed"] is True
    assert ready["blocker"] is None
    assert ready["blockers"] == []


def test_sim_to_real_rsi_reports_mae_blocker_when_real_sample_size_met():
    real_50_high_mae = [SimRealPair(f"r{i}", 0.95, 0.65, is_synthetic=False) for i in range(50)]
    res = audit_sim_to_real_and_rsi(real_50_high_mae, kl_drift=0.03, max_mae=0.15)
    assert res["real_cases"] == 50
    assert res["medium_slow_rsi_allowed"] is False
    assert res["blocker"] is not None
    assert res["blocker"].startswith("real_mae_exceeds_max:")
    assert "need_at_least_" not in res["blocker"]


def test_sim_to_real_rsi_fails_closed_on_kl_drift_and_non_finite_values():
    real_50 = [SimRealPair(f"r{i}", 0.72, 0.70, is_synthetic=False) for i in range(50)]

    drift_over = audit_sim_to_real_and_rsi(real_50, kl_drift=0.12, max_kl_drift=0.08)
    assert drift_over["drift_budget_ok"] is False
    assert drift_over["fast_rsi_allowed"] is False
    assert drift_over["medium_slow_rsi_allowed"] is False
    assert drift_over["blocker"] is not None
    assert "kl_drift_out_of_budget" in drift_over["blockers"]

    nan_drift = audit_sim_to_real_and_rsi(real_50, kl_drift=math.nan)
    assert nan_drift["drift_budget_ok"] is False
    assert nan_drift["fast_rsi_allowed"] is False
    assert nan_drift["medium_slow_rsi_allowed"] is False
    assert "invalid_kl_drift" in nan_drift["blockers"]

    nan_pair = audit_sim_to_real_and_rsi(
        real_50[:-1] + [SimRealPair("r_nan", math.nan, 0.70, is_synthetic=False)],
        kl_drift=0.03,
    )
    assert nan_pair["medium_slow_rsi_allowed"] is False
    assert nan_pair["real_mae"] is None
    assert "non_finite_real_pair_values" in nan_pair["blockers"]


def test_sim_to_real_rsi_deduplicates_real_case_ids_to_prevent_sample_gaming():
    duplicated = [SimRealPair("dup_case", 0.72, 0.70, is_synthetic=False) for _ in range(50)]
    res = audit_sim_to_real_and_rsi(duplicated, kl_drift=0.03)
    assert res["real_cases"] == 1
    assert res["duplicate_real_cases_excluded"] == 49
    assert res["medium_slow_rsi_allowed"] is False
    assert res["blocker"] == "need_at_least_50_real_cases_have_1"
