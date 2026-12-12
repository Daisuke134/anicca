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
    receipt = r.decide_with_model(window_id="w1", now_sec=105.0, generate=generate, clock=FakeClock(700.0))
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
