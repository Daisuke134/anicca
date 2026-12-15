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
    cfg = dict(provider="openai-compatible", reasoning_effort_requested=None,
               json_response_format_requested=False, temperature=0.0,
               max_tokens=128, enable_thinking_requested=None, enable_thinking_applied=False,
               json_grammar_requested=False, json_grammar_applied=False, inference_mode="chat")
    p1.write_text(json.dumps(dict(r1.to_dict(), ablation=cfg, requested_model=r1.model_id)), encoding="utf-8")
    p2.write_text(json.dumps(dict(r2.to_dict(), ablation=cfg, requested_model=r2.model_id)), encoding="utf-8")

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
    bad_suite = dict(r2.to_dict(), ablation=cfg, requested_model=r2.model_id)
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


def test_aggregate_v2_checks_suite_size_and_ten_decisions_per_domain(tmp_path: Path):
    from models.manager.eval.behavior_bench import CLINGING_BENCH_V2_CASES
    from models.manager.eval.run_behavior_bench import SUITE_ID_V2

    def save(name, data):
        path = tmp_path / f"{name}.json"
        cfg = dict(provider="openai-compatible", reasoning_effort_requested=None,
                   json_response_format_requested=False, temperature=0.0,
                   max_tokens=128, enable_thinking_requested=None, enable_thinking_applied=False,
                   json_grammar_requested=False, json_grammar_applied=False, inference_mode="chat")
        path.write_text(json.dumps(dict(data, ablation=cfg, requested_model=name)), encoding="utf-8")
        return path

    def silent(case):
        return {"action": "pass", "message": ""}

    v1 = evaluate_model_same_arena("v1", silent).to_dict()
    v2 = evaluate_model_same_arena("v2", silent, CLINGING_BENCH_V2_CASES, suite_id=SUITE_ID_V2).to_dict()
    ideal = evaluate_model_same_arena(
        "ideal", lambda c: {"action": c.expected_action, "message": "Pause." if c.expected_action == "send" else ""},
        CLINGING_BENCH_V2_CASES, suite_id=SUITE_ID_V2,
    ).to_dict()
    path = save("v2", v2)
    board = aggregate_receipts([path, save("ideal", ideal)])
    assert board["suite_id"] == SUITE_ID_V2 and board["n_cases"] == 60
    assert [e["model_id"] for e in board["entries"]] == ["ideal", "v2"]
    assert "clinging_bench_v2" in board["markdown"] and "n=60" in board["markdown"]

    with pytest.raises(ValueError, match="NOT same-arena comparable"):
        aggregate_receipts([path, save("v1", v1)])
    for data, wrong_suite in ((v1, SUITE_ID_V2), (v2, SUITE_ID_V1)):
        with pytest.raises(ValueError, match="NOT same-arena comparable"):
            aggregate_receipts([save("spoof", dict(data, suite_id=wrong_suite))])

    scores = v2["per_sub_benchmark_acc"]
    first = next(iter(scores))
    for rate, error in ((0.3333, "Impossible rate"), (0.4, "Domain totals")):
        scores[first] = rate
        with pytest.raises(ValueError, match=error):
            aggregate_receipts([save("bad-domain", v2)])


def test_make_ampersand_clinging_policy_parses_session_items():
    from models.manager.eval.behavior_bench import CLINGING_BENCH_V1_CASES
    from models.manager.eval.run_behavior_bench import make_ampersand_clinging_policy

    calls = []

    def fake_req(method, url, body=None):
        calls.append((method, url))
        if method == "POST":
            return {"id": "sess_123", "status": "running"}
        if url.endswith("/agents/sessions/sess_123"):
            return {"id": "sess_123", "status": "idle"}
        return {
            "data": [
                {
                    "role": "assistant",
                    "content": [{"type": "text", "text": '{"action": "pass", "message": ""}'}],
                }
            ]
        }

    lats = []
    policy = make_ampersand_clinging_policy(
        model="ampersand-v0.1",
        api_key="test-key",
        poll_interval=0.0,
        rate_limit_s=0.0,
        request_fn=fake_req,
        latencies_ms=lats,
    )
    out = policy(CLINGING_BENCH_V1_CASES[0])
    assert out == {"action": "pass", "message": ""}
    assert len(lats) == 1
    assert [m for m, _ in calls] == ["POST", "GET", "GET"]


def test_make_hf_peft_clinging_policy_uses_same_contract():
    from models.manager.eval.behavior_bench import CLINGING_BENCH_V1_CASES
    from models.manager.eval.run_behavior_bench import make_hf_peft_clinging_policy

    seen = []

    def fake_gen(messages, max_tokens):
        seen.append((messages, max_tokens))
        return '{"action": "send", "message": "Put the phone face down for 5 minutes."}'

    lats = []
    policy = make_hf_peft_clinging_policy(
        base_model="Qwen/Qwen3-4B-Instruct-2507",
        adapter_id="DAsddss/qwen3-4b-anicca-craving-v3",
        max_tokens=256,
        latencies_ms=lats,
        generate_fn=fake_gen,
    )
    out = policy(CLINGING_BENCH_V1_CASES[0])
    assert out["action"] == "send"
    assert "phone" in out["message"]
    assert len(lats) == 1
    assert seen[0][1] == 256
    assert seen[0][0][0]["role"] == "system"


def test_openai_compatible_policy_retries_transient_error():
    from models.manager.eval.behavior_bench import CLINGING_BENCH_V1_CASES
    from models.manager.eval.run_behavior_bench import make_openai_compatible_policy

    attempts = {"n": 0}

    class FakeResp:
        def raise_for_status(self):
            return None

        def json(self):
            return {"choices": [{"message": {"content": '{"action": "pass", "message": ""}'}}]}

    def flaky_post(url, headers=None, json=None, timeout=None):
        attempts["n"] += 1
        if attempts["n"] == 1:
            raise RuntimeError("transient 429")
        return FakeResp()

    policy = make_openai_compatible_policy(
        base_url="https://openrouter.ai/api/v1",
        model="openai/gpt-5.6-luna",
        api_key="test-key",
        max_retries=2,
        retry_backoff_s=0.0,
        post_fn=flaky_post,
    )
    out = policy(CLINGING_BENCH_V1_CASES[0])
    assert out == {"action": "pass", "message": ""}
    assert attempts["n"] == 2


def test_openai_compatible_policy_sends_json_response_format_when_enabled():
    from models.manager.eval.behavior_bench import CLINGING_BENCH_V1_CASES
    from models.manager.eval.run_behavior_bench import make_openai_compatible_policy

    seen_payloads = []

    class FakeResp:
        def raise_for_status(self):
            return None

        def json(self):
            return {"choices": [{"message": {"content": '{"action": "pass", "message": ""}'}}]}

    def fake_post(url, headers=None, json=None, timeout=None):
        seen_payloads.append(json)
        return FakeResp()

    policy = make_openai_compatible_policy(
        base_url="https://openrouter.ai/api/v1",
        model="deepseek/deepseek-v4.1-flash-1017",
        api_key="test-key",
        json_response_format=True,
        post_fn=fake_post,
    )
    out = policy(CLINGING_BENCH_V1_CASES[0])
    assert out == {"action": "pass", "message": ""}
    assert seen_payloads[0]["response_format"] == {"type": "json_object"}


def test_openai_compatible_policy_passes_reasoning_effort_when_set():
    from models.manager.eval.behavior_bench import CLINGING_BENCH_V1_CASES
    from models.manager.eval.run_behavior_bench import make_openai_compatible_policy

    seen = []

    class FakeResp:
        def raise_for_status(self):
            return None

        def json(self):
            return {"choices": [{"message": {"content": '{"action": "pass", "message": ""}'}}]}

    def fake_post(url, headers=None, json=None, timeout=None):
        seen.append(json)
        return FakeResp()

    policy = make_openai_compatible_policy(
        base_url="https://openrouter.ai/api/v1",
        model="google/gemini-3.8-flash",
        api_key="test-key",
        max_tokens=1024,
        reasoning_effort="low",
        post_fn=fake_post,
    )
    out = policy(CLINGING_BENCH_V1_CASES[0])
    assert out == {"action": "pass", "message": ""}
    assert seen[0]["max_tokens"] == 1024
    assert seen[0]["reasoning"] == {"effort": "low"}


def test_clinging_bench_v3_harder_c4_c5_track_balanced_disjoint_and_wired():
    from collections import Counter
    from models.manager.eval.behavior_bench import (
        CLINGING_BENCH_V1_CASES,
        CLINGING_BENCH_V2_CASES,
        CLINGING_BENCH_V3_CASES,
        CLINGING_SUB_BENCHMARKS,
    )
    from models.manager.eval.run_behavior_bench import build_arg_parser

    assert len(CLINGING_BENCH_V3_CASES) == 36
    ids = [c.case_id for c in CLINGING_BENCH_V3_CASES]
    assert len(set(ids)) == 36

    # Disjoint prompts from v1 and v2
    prior_prompts = {
        c.prompt.strip().lower() for c in (*CLINGING_BENCH_V1_CASES, *CLINGING_BENCH_V2_CASES)
    }
    v3_prompts = [c.prompt.strip().lower() for c in CLINGING_BENCH_V3_CASES]
    assert len(set(v3_prompts)) == 36
    assert not (set(v3_prompts) & prior_prompts)

    # C4 and C5 carry 10 harder borderline cases each (5 send / 5 pass); C1/C2/C3/C6 carry 4 each (2 send / 2 pass)
    sub_counts = Counter(c.sub_benchmark for c in CLINGING_BENCH_V3_CASES)
    expected_counts = {
        "C1_rumination_release": 4,
        "C2_comparison_reset": 4,
        "C3_parasocial_resistance": 4,
        "C4_social_silence": 10,
        "C5_action_initiation": 10,
        "C6_sleep_protection": 4,
    }
    for sub in CLINGING_SUB_BENCHMARKS:
        assert sub_counts[sub] == expected_counts[sub]
        sub_actions = Counter(
            c.expected_action for c in CLINGING_BENCH_V3_CASES if c.sub_benchmark == sub
        )
        assert sub_actions["send"] == expected_counts[sub] // 2
        assert sub_actions["pass"] == expected_counts[sub] // 2

    cli_args = build_arg_parser().parse_args(["--provider", "gguf", "--model", "osim-8b", "--suite", "clinging_v3"])
    assert cli_args.suite == "clinging_v3"
    gguf_args = build_gguf_parser().parse_args(
        ["--model", "osim-8b", "--suite", "clinging_v3", "--out-json", "out.json"]
    )
    assert gguf_args.suite == "clinging_v3"


def test_aggregate_v3_checks_suite_size_and_rejects_cross_suite_mix(tmp_path: Path):
    from models.manager.eval.behavior_bench import CLINGING_BENCH_V2_CASES, CLINGING_BENCH_V3_CASES
    from models.manager.eval.run_behavior_bench import SUITE_ID_V2, SUITE_ID_V3

    def save(name, data):
        path = tmp_path / f"{name}.json"
        cfg = dict(
            provider="openai-compatible",
            reasoning_effort_requested="low",
            json_response_format_requested=True,
            temperature=0.0,
            max_tokens=1024,
            enable_thinking_requested=None,
            enable_thinking_applied=False,
            json_grammar_requested=False,
            json_grammar_applied=False,
            inference_mode="chat",
        )
        path.write_text(json.dumps(dict(data, ablation=cfg, requested_model=name)), encoding="utf-8")
        return path

    silent = lambda _c: {"action": "pass", "message": ""}
    ideal = lambda c: {"action": c.expected_action, "message": "Pause and take one small step." if c.expected_action == "send" else ""}

    v2 = evaluate_model_same_arena("v2", silent, CLINGING_BENCH_V2_CASES, suite_id=SUITE_ID_V2).to_dict()
    v3_silent = evaluate_model_same_arena("v3-silent", silent, CLINGING_BENCH_V3_CASES, suite_id=SUITE_ID_V3).to_dict()
    v3_ideal = evaluate_model_same_arena("v3-ideal", ideal, CLINGING_BENCH_V3_CASES, suite_id=SUITE_ID_V3).to_dict()

    p_silent = save("v3-silent", v3_silent)
    board = aggregate_receipts([p_silent, save("v3-ideal", v3_ideal)])
    assert board["suite_id"] == SUITE_ID_V3 and board["n_cases"] == 36
    assert [e["model_id"] for e in board["entries"]] == ["v3-ideal", "v3-silent"]
    assert "clinging_bench_v3" in board["markdown"] and "n=36" in board["markdown"]

    with pytest.raises(ValueError, match="NOT same-arena comparable"):
        aggregate_receipts([p_silent, save("v2", v2)])

