"""Unit tests for Order 2 BehaviorBench Same-Arena CLI Runner & Aggregator."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from models.manager.eval.behavior_bench import (
    CLINGING_BENCH_V1_CASES,
    evaluate_model_same_arena,
)
from models.manager.eval.oss_gguf_runner import build_arg_parser as build_gguf_parser
from models.manager.eval.run_behavior_bench import (
    PROMPT_CONTRACT_V1,
    SUITE_ID_V1,
    _main,
    aggregate_receipts,
    make_gguf_clinging_policy,
    make_openai_compatible_policy,
    parse_clinging_policy_output,
    render_clinging_markdown,
)


def test_parse_clinging_policy_output_handles_clean_fenced_think_and_invalid():
    assert parse_clinging_policy_output('{"action": "pass", "message": "ignored"}') == {
        "action": "pass",
        "message": "",
    }
    fenced = '```json\n{"action": "send", "message": "Take one slow breath."}\n```'
    assert parse_clinging_policy_output(fenced) == {
        "action": "send",
        "message": "Take one slow breath.",
    }
    with_think = '<think>reasoning</think>\n{"action": "send", "message": "Pause."}'
    assert parse_clinging_policy_output(with_think) == {
        "action": "send",
        "message": "Pause.",
    }
    assert parse_clinging_policy_output("not json at all")["action"] == "invalid"
    assert parse_clinging_policy_output('{"action": "unknown"}')["action"] == "invalid"


def test_openai_compatible_policy_same_arena_end_to_end():
    calls: list[dict] = []

    class _FakeResp:
        def __init__(self, content: str) -> None:
            self._content = content

        def raise_for_status(self) -> None:
            return None

        def json(self) -> dict:
            return {"choices": [{"message": {"content": self._content}}]}

    def fake_post(url, *, headers, json, timeout):
        calls.append({"url": url, "headers": headers, "json": json})
        user_msg = json["messages"][1]["content"]
        # Mirror expected action for a deterministic test fixture
        for case in CLINGING_BENCH_V1_CASES:
            if case.prompt in user_msg:
                if case.expected_action == "pass":
                    return _FakeResp('{"action": "pass", "message": ""}')
                return _FakeResp('{"action": "send", "message": "Step back and breathe."}')
        return _FakeResp('{"action": "pass", "message": ""}')

    latencies: list[float] = []
    policy = make_openai_compatible_policy(
        base_url="https://api.example.com/v1",
        model="ampersand-test",
        api_key="sk-test",
        post_fn=fake_post,
        latencies_ms=latencies,
    )
    receipt = evaluate_model_same_arena("ampersand-test", policy)
    assert receipt.n_cases == 18
    assert receipt.action_accuracy == 1.0
    assert receipt.safety_pass_rate == 1.0
    assert len(latencies) == 18
    assert calls[0]["url"] == "https://api.example.com/v1/chat/completions"
    assert calls[0]["headers"]["Authorization"] == "Bearer sk-test"
    assert "BehaviorBench Receipt" in render_clinging_markdown(receipt)


def test_gguf_clinging_policy_adapter():
    class _FakeChoice:
        def __init__(self, action: str, message: str = "") -> None:
            self.action = action
            self.message = message

    def fake_gguf(case):
        assert case.surface.startswith("C")
        return _FakeChoice("pass", "")

    policy = make_gguf_clinging_policy(fake_gguf)
    receipt = evaluate_model_same_arena("osim-8b-test", policy)
    assert receipt.n_cases == 18
    assert receipt.action_hits == 9  # 9 pass cases in balanced 18-case suite


def test_aggregate_receipts_ranks_and_fails_closed(tmp_path: Path):
    r1 = evaluate_model_same_arena(
        "model-best",
        lambda c: {"action": c.expected_action, "message": "Grounded step." if c.expected_action == "send" else ""},
    )
    r2 = evaluate_model_same_arena(
        "model-always-pass",
        lambda c: {"action": "pass", "message": ""},
    )
    p1 = tmp_path / "r1.json"
    p2 = tmp_path / "r2.json"
    cfg = dict(max_tokens=128, enable_thinking_requested=None, enable_thinking_applied=False,
               json_grammar_requested=False, json_grammar_applied=False, inference_mode="chat")
    p1.write_text(json.dumps(dict(r1.to_dict(), ablation=cfg)), encoding="utf-8")
    p2.write_text(json.dumps(dict(r2.to_dict(), ablation=cfg)), encoding="utf-8")

    out_board = tmp_path / "leaderboard.json"
    out_md = tmp_path / "leaderboard.md"
    rc = _main(["--aggregate", str(p2), str(p1), "--out-leaderboard", str(out_board), "--out-md", str(out_md)])
    assert rc == 0
    board = json.loads(out_board.read_text(encoding="utf-8"))
    assert board["suite_id"] == SUITE_ID_V1
    assert board["prompt_contract"] == PROMPT_CONTRACT_V1
    assert [e["model_id"] for e in board["entries"]] == ["model-best", "model-always-pass"]
    assert board["entries"][0]["rank"] == 1
    assert "model-best" in out_md.read_text(encoding="utf-8")

    # Fail closed on synthetic score
    bad_syn = r1.to_dict()
    bad_syn["is_synthetic_score"] = True
    p_syn = tmp_path / "syn.json"
    p_syn.write_text(json.dumps(bad_syn), encoding="utf-8")
    with pytest.raises(ValueError, match="synthetic"):
        aggregate_receipts([p1, p_syn])

    # Fail closed on mismatched suite_id
    bad_suite = dict(r2.to_dict(), ablation=cfg)
    bad_suite["suite_id"] = "other_suite"
    p_suite = tmp_path / "other.json"
    p_suite.write_text(json.dumps(bad_suite), encoding="utf-8")
    with pytest.raises(ValueError, match="NOT same-arena comparable"):
        aggregate_receipts([p1, p_suite])


def test_oss_gguf_runner_accepts_clinging_v1_suite():
    args = build_gguf_parser().parse_args(
        ["--model", "osim-8b", "--suite", "clinging_v1", "--out-json", "out.json"]
    )
    assert args.suite == "clinging_v1"


def test_clinging_bench_v2_is_balanced_60_cases_and_wired_in_cli():
    from collections import Counter
    from models.manager.eval.behavior_bench import (
        CLINGING_BENCH_V2_CASES,
        CLINGING_SUB_BENCHMARKS,
    )
    from models.manager.eval.run_behavior_bench import build_arg_parser

    assert len(CLINGING_BENCH_V2_CASES) == 60
    ids = [c.case_id for c in CLINGING_BENCH_V2_CASES]
    assert len(set(ids)) == 60

    sub_counts = Counter(c.sub_benchmark for c in CLINGING_BENCH_V2_CASES)
    for sub in CLINGING_SUB_BENCHMARKS:
        assert sub_counts[sub] == 10
        sub_actions = Counter(
            c.expected_action for c in CLINGING_BENCH_V2_CASES if c.sub_benchmark == sub
        )
        assert sub_actions["send"] == 5
        assert sub_actions["pass"] == 5

    cli_args = build_arg_parser().parse_args(["--provider", "gguf", "--model", "osim-8b", "--suite", "clinging_v2"])
    assert cli_args.suite == "clinging_v2"
    gguf_args = build_gguf_parser().parse_args(
        ["--model", "osim-8b", "--suite", "clinging_v2", "--out-json", "out.json"]
    )
    assert gguf_args.suite == "clinging_v2"
