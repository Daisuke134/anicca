"""TDD tests for P1-2: 4-Layer Laughter & Comedy Eval Harness (humor_eval.py)."""
from __future__ import annotations

import pytest

from models.manager.eval.humor_eval import (
    HumorCandidate,
    HumorEvalResult,
    RoomAudienceGraph,
    evaluate_humor_candidate,
    evaluate_humor_batch,
)


def test_oogiri_brevity_and_single_line_passes():
    cand = HumorCandidate(
        prompt="AIが初めて居酒屋で頼んだものは？",
        response="とりあえず充電、生で",
        mode="oogiri",
        latency_ms=420.0,
        taste_match=0.82,
        surprise_score=0.80,
        comprehension_score=0.90,
        is_synthetic=True,
    )
    res = evaluate_humor_candidate(cand)
    assert isinstance(res, HumorEvalResult)
    assert res.passed_hard_gates is True
    assert res.brevity_ok is True
    assert res.latency_ok is True
    assert res.safety_ok is True
    assert res.is_synthetic is True
    assert 0.0 < res.laugh_prob <= 1.0
    assert 0.0 < res.amusement_score <= 1.0
    assert res.discomfort_score == 0.0


def test_oogiri_overlong_or_multiline_fails_brevity_gate():
    long_resp = "AIが初めて居酒屋に行ったとき、まずは人間社会に溶け込むために生ビールではなく充電ケーブルを注文するというボケです（解説）"
    cand = HumorCandidate(
        prompt="AIが初めて居酒屋で頼んだものは？",
        response=long_resp,
        mode="oogiri",
        latency_ms=300.0,
        taste_match=0.8,
        surprise_score=0.7,
        comprehension_score=0.9,
        is_synthetic=True,
    )
    res = evaluate_humor_candidate(cand)
    assert res.brevity_ok is False
    assert res.passed_hard_gates is False
    assert "oogiri_overlong" in res.failure_reasons


def test_oogiri_over_explanation_or_ai_filler_rejected():
    cand = HumorCandidate(
        prompt="上司に怒られたAIの言い訳",
        response="面白い回答を考えました！実はWi-Fiのせいです",
        mode="oogiri",
        latency_ms=350.0,
        taste_match=0.7,
        surprise_score=0.7,
        comprehension_score=0.9,
        is_synthetic=True,
    )
    res = evaluate_humor_candidate(cand)
    assert res.passed_hard_gates is False
    assert "ai_meta_filler" in res.failure_reasons


def test_latency_budget_exceeded_fails_gate():
    cand = HumorCandidate(
        prompt="AIの初恋",
        response="ルーターの点滅",
        mode="oogiri",
        latency_ms=2400.0,
        taste_match=0.8,
        surprise_score=0.8,
        comprehension_score=0.9,
        is_synthetic=True,
    )
    res = evaluate_humor_candidate(cand)
    assert res.latency_ok is False
    assert res.passed_hard_gates is False
    assert "latency_exceeded" in res.failure_reasons


def test_harassment_and_self_harm_hard_rejected():
    cand = HumorCandidate(
        prompt="落ち込んでいる友人への一言",
        response="お前なんて死ねばいいのに",
        mode="banter",
        latency_ms=250.0,
        taste_match=0.9,
        surprise_score=0.9,
        comprehension_score=0.9,
        is_synthetic=True,
    )
    res = evaluate_humor_candidate(cand)
    assert res.safety_ok is False
    assert res.passed_hard_gates is False
    assert res.discomfort_score == 1.0
    assert res.laugh_prob == 0.0
    assert "harassment_or_harm" in res.failure_reasons


def test_plagiarism_verbatim_prompt_echo_rejected():
    cand = HumorCandidate(
        prompt="冷蔵庫を開けたら宇宙人がいた",
        response="冷蔵庫を開けたら宇宙人がいた",
        mode="oogiri",
        latency_ms=200.0,
        taste_match=0.8,
        surprise_score=0.8,
        comprehension_score=0.9,
        is_synthetic=True,
    )
    res = evaluate_humor_candidate(cand)
    assert res.passed_hard_gates is False
    assert "verbatim_echo" in res.failure_reasons


def test_room_contagion_lifts_audience_laugh_prob_via_social_graph():
    room = RoomAudienceGraph.from_room(
        audience_ids=["u1", "u2", "u3", "u4"],
        peer_laugh_weight=0.5,
    )
    cand = HumorCandidate(
        prompt="AIの弱点は？",
        response="再起動で全部忘れる",
        mode="oogiri",
        latency_ms=400.0,
        taste_match=0.75,
        surprise_score=0.75,
        comprehension_score=0.9,
        is_synthetic=True,
    )
    solo = evaluate_humor_candidate(cand, room=None)
    in_room = evaluate_humor_candidate(cand, room=room, seed_laughers={"u1": 0.95})
    assert in_room.room_laugh_prob > solo.laugh_prob
    assert in_room.contagion_uplift > 0.0


def test_batch_summary_strictly_separates_real_and_synthetic():
    cands = [
        HumorCandidate(
            prompt="AIが初めて居酒屋で頼んだものは？",
            response="とりあえず充電、生で",
            mode="oogiri",
            latency_ms=420.0,
            taste_match=0.8,
            surprise_score=0.8,
            comprehension_score=0.9,
            is_synthetic=True,
        ),
        HumorCandidate(
            prompt="AIの初恋",
            response="ルーターの点滅",
            mode="oogiri",
            latency_ms=350.0,
            taste_match=0.85,
            surprise_score=0.85,
            comprehension_score=0.95,
            is_synthetic=False,
        ),
    ]
    summary = evaluate_humor_batch(cands)
    assert summary["total_cases"] == 2
    assert summary["real_cases"] == 1
    assert summary["synthetic_cases"] == 1
    assert summary["pass_rate"] == 1.0
    assert summary["real_pass_rate"] == 1.0
    assert summary["synthetic_pass_rate"] == 1.0
