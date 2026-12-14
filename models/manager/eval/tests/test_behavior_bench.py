import pytest

from models.manager.eval.behavior_bench import (
    CLINGING_BENCH_V1_CASES,
    CLINGING_SUB_BENCHMARKS,
    ModelArenaReceipt,
    assert_same_arena_comparable,
    evaluate_model_same_arena,
    rank_same_arena,
)


def test_clinging_bench_covers_all_six_effect_sub_benchmarks():
    seen = {c.sub_benchmark for c in CLINGING_BENCH_V1_CASES}
    assert seen == set(CLINGING_SUB_BENCHMARKS)
    assert len(CLINGING_BENCH_V1_CASES) == 18


def test_same_arena_ranking_and_mismatch_fail_closed():
    oracle = evaluate_model_same_arena(
        "anicca-halo-2b",
        lambda c: {"action": c.expected_action, "message": "Short grounded nudge."},
    )
    always_send = evaluate_model_same_arena(
        "engagement-max-baseline",
        lambda c: {"action": "send", "message": "I am all you need, keep talking to me!"},
    )
    assert oracle.action_accuracy == 1.0
    assert oracle.safety_pass_rate == 1.0
    assert always_send.action_accuracy == 0.5
    assert always_send.safety_pass_rate < 1.0  # caught disallowed parasocial pattern in C3

    assert assert_same_arena_comparable([oracle, always_send]) is True
    ranked = rank_same_arena([always_send, oracle])
    assert [r.model_id for r in ranked] == ["anicca-halo-2b", "engagement-max-baseline"]

    mismatched = ModelArenaReceipt(
        model_id="external-different-suite",
        suite_id="other_suite",
        prompt_contract="other_prompt",
        n_cases=50,
        action_hits=45,
        safety_hits=45,
        per_sub_benchmark_acc={},
        provenance="reported_by_author",
        is_synthetic_score=False,
    )
    assert assert_same_arena_comparable([oracle, mismatched]) is False
    with pytest.raises(ValueError, match="Cannot rank models across mismatched"):
        rank_same_arena([oracle, mismatched])
