"""R-08: the live runner must time the real model call, and the arena must say when its policy is the oracle."""
from __future__ import annotations

from models.manager.simulation.youtube_live_arena import LiveChatWindow, YouTubeLiveArena
from models.manager.simulation.youtube_live_runner import LiveChatMessage, YouTubeLiveProductionRunner


class FakeClock:
    def __init__(self, step_ms: float) -> None:
        self.t = 0.0
        self.step = step_ms / 1000.0

    def __call__(self) -> float:
        self.t += self.step
        return self.t


def _runner() -> YouTubeLiveProductionRunner:
    r = YouTubeLiveProductionRunner(window_sec=10.0, latency_budget_ms=2000.0)
    r.ingest_message(LiveChatMessage("m1", "viewer_secret", "これどうすればいい？", 100.0))
    return r


def test_latency_is_measured_around_the_model_call_not_passed_in() -> None:
    prompts = []

    def generate(prompt: str) -> str:
        prompts.append(prompt)
        return '{"action": "send", "message": "まず一呼吸。次の一手いこう！"}'

    r = _runner()
    receipt = r.decide_with_model(
        window_id="w1", now_sec=105.0, generate=generate,
        clock=iter((0.0, 0.01, 0.71, 0.72)).__next__,
    )
    assert receipt.decision_ms == 720.0
    assert receipt.latency_ms == 700.0
    assert receipt.latency_source == "measured_model_call"
    assert receipt.latency_ok is True
    # The prompt carries window metrics only, never raw chat text or author ids.
    assert "viewer_secret" not in prompts[0] and "どうすれば" not in prompts[0]
    assert "chat_velocity_per_min" in prompts[0]


def test_slow_model_call_is_forced_to_pass() -> None:
    r = _runner()
    receipt = r.decide_with_model(
        window_id="w2", now_sec=105.0,
        generate=lambda p: '{"action": "send", "message": "遅いツッコミ"}',
        clock=FakeClock(2600.0),
    )
    assert receipt.latency_ms == 2600.0
    assert receipt.latency_ok is False
    assert receipt.decision == "pass"


def test_model_pass_or_unparseable_output_never_speaks() -> None:
    r = _runner()
    for raw in ('{"action": "pass", "message": ""}', "sure! here is a joke", '{"action": "send", "message": ""}'):
        receipt = r.decide_with_model(window_id="w3", now_sec=105.0, generate=lambda p, raw=raw: raw, clock=FakeClock(300.0))
        assert receipt.decision == "pass"
        assert receipt.tts_chunks == ()


def test_model_call_that_raises_is_a_pass_with_measured_latency() -> None:
    def boom(prompt: str) -> str:
        raise RuntimeError("model down")

    r = _runner()
    receipt = r.decide_with_model(window_id="w4", now_sec=105.0, generate=boom, clock=FakeClock(150.0))
    assert receipt.decision == "pass"
    assert receipt.latency_ms == 150.0
    assert receipt.guardrail_reason == "model_error"


def test_caller_supplied_latency_is_labeled_as_such() -> None:
    r = _runner()
    receipt = r.evaluate_and_act(window_id="w5", now_sec=105.0, candidate_text="一呼吸しよう。", latency_ms=500.0)
    assert receipt.latency_source == "caller_supplied"


def test_arena_reports_which_policy_produced_the_uplift() -> None:
    windows = [
        LiveChatWindow(f"w{i}", 30.0, 0.8, 0.5, "一呼吸しよう。", 600.0, should_intervene=(i % 2 == 0))
        for i in range(6)
    ]
    arena = YouTubeLiveArena()
    oracle = arena.run_paired_ab(windows)
    assert oracle["policy"] == "oracle_should_intervene"
    never = YouTubeLiveArena().run_paired_ab(windows, policy=lambda w: False, policy_name="never_send")
    assert never["policy"] == "never_send"
    assert never["paired_gain_over_pass"] == 0.0


def test_budget_is_exclusive_in_runner_and_arena() -> None:
    r = _runner()
    receipt = r.decide_with_model(
        window_id="w", now_sec=105.0, clock=FakeClock(2000.0),
        generate=lambda _: '{"action":"send","message":"Hi!"}',
    )
    assert receipt.decision == "pass" and not receipt.latency_ok
    window = LiveChatWindow("w", 30.0, 0.8, 0.5, "Hi!", 2000.0, True)
    assert not r.arena.evaluate_window(window, send=True).latency_ok
    assert r.arena.run_paired_ab([window])["paired_gain_over_pass"] == 0


def test_only_valid_model_json_counts_as_a_decision() -> None:
    r = _runner()
    for raw in ("", "{}", '{"action":"send","message":123}', '{"action":"pass","message":"hi"}'):
        receipt = r.decide_with_model(
            window_id="w", now_sec=105.0, generate=lambda _, raw=raw: raw,
        )
        assert receipt.decision == "pass"
        assert receipt.guardrail_reason == "invalid_model_output"


def test_latency_probe_measures_through_chunking_and_keeps_fixture_label() -> None:
    from models.manager.simulation.youtube_live_benchmark import measure_windows

    result = measure_windows(
        lambda _: '{"action":"send","message":"private line"}', clock=FakeClock(2000.0),
    )
    assert result["is_synthetic"] is True
    assert result["errors"] == 0
    assert result["within_budget"] == 0
    assert "private line" not in str(result)
    for row in result["windows"]:
        assert row["decision"] == "send"
        assert row["chunk_count"] > 0
        assert row["model_ms"] < row["decision_ms"] == 2000.0


def test_latency_probe_does_not_count_fast_failures_as_pass_decisions() -> None:
    from models.manager.simulation.youtube_live_benchmark import measure_windows

    def broken(_):
        raise RuntimeError("model unavailable")

    for generate in (broken, lambda _: "invalid"):
        result = measure_windows(generate)
        assert result["errors"] == len(result["windows"]) > 0
        assert result["within_budget"] == 0
    valid = measure_windows(lambda _: '{"action":"pass","message":""}')
    assert valid["errors"] == 0
    assert valid["within_budget"] == len(valid["windows"]) > 0
    assert all(row["chunk_count"] == 0 for row in valid["windows"])


def test_live_probe_scores_actions_separately_from_speed():
    from models.manager.simulation.youtube_live_benchmark import measure_windows

    silent = '{"action":"pass","message":""}'
    speech = '{"action":"send","message":"Hi!"}'
    for answer, false, missed in ((silent, 0, 6), (speech, 6, 0)):
        report = measure_windows(lambda _: answer, clock=FakeClock(500))
        assert report["distinct_inputs"] == 4
        assert report["within_budget"] == 12
        assert report["false_sends"] == false and report["missed_sends"] == missed
        assert report["decision_accuracy"] == 0.5
        assert report["correct_within_budget"] == 6
        assert not report["passed"]

    answers = iter([speech, silent, silent, speech] * 3)
    late = measure_windows(lambda _: next(answers), clock=FakeClock(2000))
    assert late["correct_decisions"] == 12
    assert late["correct_within_budget"] == 0
    assert not late["passed"]


def test_live_probe_never_credits_forced_silence(monkeypatch):
    from models.manager.simulation.youtube_live_benchmark import measure_windows

    invalid = measure_windows(lambda _: "not JSON")
    assert invalid["errors"] == 12 and invalid["missed_sends"] == 6
    assert invalid["correct_decisions"] == 0
    original = YouTubeLiveProductionRunner.decide_with_model

    def slow(self, **kwargs):
        return original(self, clock=FakeClock(2200), **kwargs)

    monkeypatch.setattr(YouTubeLiveProductionRunner, "decide_with_model", slow)
    late = measure_windows(lambda _: '{"action":"send","message":"Hi!"}')
    assert all(row["decision"] == "pass" for row in late["windows"])
    assert late["correct_decisions"] == 0
    assert late["correct_within_budget"] == 0


def test_live_probe_cli_requires_correct_on_time_decisions(tmp_path, monkeypatch, capsys):
    import json
    import sys
    from types import SimpleNamespace
    from models.manager.simulation.youtube_live_benchmark import main

    model = tmp_path / "stub.gguf"
    model.write_bytes(b"stub")
    monkeypatch.setattr(sys, "argv", ["probe", str(model)])
    silent = '{"action":"pass","message":""}'
    speech = '{"action":"send","message":"Hi!"}'
    answers = iter([silent] * 12 + [speech, silent, silent, speech] * 3)

    def generate(**kwargs):
        return {"choices": [{"message": {"content": next(answers)}}]}

    monkeypatch.setitem(sys.modules, "llama_cpp", SimpleNamespace(
        Llama=lambda **kwargs: SimpleNamespace(create_chat_completion=generate),
        LlamaGrammar=SimpleNamespace(from_string=lambda *args, **kwargs: None),
        __version__="stub",
    ))
    assert main() == 1
    capsys.readouterr()
    assert main() == 0
    report = json.loads(capsys.readouterr().out)
    assert report["passed"] and report["correct_within_budget"] == 12
    assert [r["expected_decision"] for r in report["windows"]] == ["send", "pass", "pass", "send"] * 3
    assert all(r["correct"] and r["within_budget"] for r in report["windows"])


def test_deadline_covers_prompt_and_chunking_before_storing_a_send():
    runner = _runner()
    for timings in ((0.0, 1.5, 1.75, 2.0), (0.0, 0.5, 0.75, 2.1)):
        receipt = runner.decide_with_model(
            window_id="late", now_sec=105, clock=iter(timings).__next__,
            generate=lambda _: '{"action":"send","message":"Hi!"}',
        )
        assert receipt.decision == "pass" and not receipt.tts_chunks
        assert not receipt.latency_ok
        assert receipt.latency_ms == 250
        assert receipt.decision_ms == timings[-1] * 1000
        assert runner.decisions[-1] is receipt
    assert len(runner.decisions) == 2


def test_paired_ab_reports_late_attempts_separately_from_late_sends():
    arena = YouTubeLiveArena()
    window = LiveChatWindow("w", 30.0, 0.8, 0.5, "Hi!", 2000.0, True)
    summary = arena.run_paired_ab([window])
    assert summary["late_sends_blocked"] == 1
    assert summary["latency_violations"] == 0
    assert arena.run_paired_ab([window], policy=lambda _: False)["late_sends_blocked"] == 0


def test_probe_records_actual_paired_world_steps():
    from models.manager.simulation.youtube_live_benchmark import measure_windows

    report = measure_windows(lambda _: '{"action":"send","message":"Hi!"}')
    assert report["paired_windows"] == len(report["windows"]) == 12
    assert report["world_surface"] == "youtube_live"


def test_compact_cpu_policy_requires_an_explicit_model_choice():
    import json
    from models.manager.simulation.youtube_live_benchmark import decode_compact

    assert json.loads(decode_compact("NO")) == {"action": "pass", "message": ""}
    assert json.loads(decode_compact("YES")) == {
        "action": "send", "message": "Let's take it one step at a time.",
    }
    for raw in ("NO No", "YES ok", "SEND ", "", "no"):
        assert decode_compact(raw) == ""


def test_compact_policy_sees_synthetic_texts_only_and_no_expected_actions():
    import json
    from models.manager.simulation.youtube_live_benchmark import measure_windows

    observed = []

    def local(prompt):
        observed.append(json.loads(prompt))
        return '{"action":"pass","message":""}'

    report = measure_windows(local, compact=True)
    assert observed[:4] == [["help?"], ["草", "笑", "www"], [], ["help?", "迷", "hi", "hi", "hi"]]
    assert report["correct_within_budget"] == 6
    assert report["policy"] == "local_fixture_choice_fixed_line"
    assert not report["passed"]


def test_probe_rejects_correct_decisions_without_paired_world_steps(monkeypatch):
    from models.manager.simulation.anicca_world import AniccaWorld
    from models.manager.simulation.youtube_live_benchmark import measure_windows

    original = AniccaWorld.step

    def missing_control(self, action):
        outcome = original(self, action)
        if action.kind == "none":
            self.trajectory_log.pop()
        return outcome

    monkeypatch.setattr(AniccaWorld, "step", missing_control)
    speech = '{"action":"send","message":"Hi!"}'
    silence = '{"action":"pass","message":""}'
    answers = iter([speech, silence, silence, speech] * 3)
    report = measure_windows(lambda _: next(answers))
    assert report["correct_within_budget"] == 12
    assert report["paired_windows"] == 0
    assert not report["passed"]


def test_cpu_probe_clock_failure_prevents_a_pass_without_altering_policy_accuracy():
    import json
    from models.manager.simulation.youtube_live_benchmark import decode_compact, measure_windows

    for end in (-1, float("-inf"), float("nan"), float("inf")):
        answers = iter(["YES", "NO", "NO", "YES"] * 3)
        times = iter([0, end] + [0, 0.25] * 11)
        result = measure_windows(lambda _: decode_compact(next(answers)), clock=times.__next__)
        assert result["correct_decisions"] == 12
        assert not result["passed"]
        assert result["within_budget"] == 11
        assert result["windows"][0]["decision_ms"] is None
        assert result["median_decision_ms"] is None
        json.dumps(result, allow_nan=False)


def test_cpu_probe_keeps_the_duration_used_for_its_budget_decision():
    from models.manager.simulation.youtube_live_benchmark import decode_compact, measure_windows

    clock = iter([0, 1.99999999] * 12)
    result = measure_windows(lambda _: decode_compact("NO"), clock=clock.__next__)
    assert result["within_budget"] == 12
    assert result["median_decision_ms"] < 2000
    assert all(row["decision_ms"] < 2000 for row in result["windows"])
