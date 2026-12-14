"""R-07: the 500-case suite must come from real logged decisions, scored by IPW."""
from dataclasses import asdict, replace
import random

import pytest

from models.manager.eval.benchmark_builder import SOURCE_CATALOG, build_managerbench_v2
from models.manager.eval.real_policy_bench import (
    RealPolicyCase,
    bootstrap_ci95,
    ipw_policy_value,
    load_hillstrom_real_cases,
    run_real_policy_benchmark,
    render_hillstrom_context,
    render_real_policy_markdown,
)


def test_loads_500_real_hillstrom_cases_deterministically():
    a = load_hillstrom_real_cases(500, seed=0)
    b = load_hillstrom_real_cases(500, seed=0)
    assert len(a) == 500
    assert [c.case_id for c in a] == [c.case_id for c in b]
    assert len({c.case_id for c in a}) == 500
    assert all(not c.is_synthetic for c in a)
    assert all(c.source == "hillstrom_minethatdata" for c in a)
    assert all(c.logged_action in ("send", "pass") and c.propensity == 0.5 for c in a)
    # Stratified subsample keeps the split's balance (~50% treated, visit ~10-15%).
    treated = sum(c.logged_action == "send" for c in a)
    assert 230 <= treated <= 270
    assert 0.08 <= sum(c.outcome for c in a) / 500 <= 0.18
    # Contexts are rendered from the real row, not a template.
    assert len({c.context for c in a}) > 400
    assert "Case 0" not in a[0].context


def test_refuses_a_changed_source_file(tmp_path):
    fake = tmp_path / "cases_test.jsonl"
    fake.write_text("{}\n", encoding="utf-8")
    with pytest.raises(ValueError, match="sha256"):
        load_hillstrom_real_cases(10, path=fake)


def _case(i, action, y):
    return RealPolicyCase(
        case_id=f"c{i}", surface="email", context="ctx", logged_action=action,
        propensity=0.5, outcome=float(y), source="test",
    )


def test_ipw_value_matches_hand_computation():
    cases = [_case(0, "send", 1), _case(1, "send", 0), _case(2, "pass", 1), _case(3, "pass", 0)]
    # Always-send matches rows 0,1: (1/0.5 * 1 + 1/0.5 * 0) / 4 = 0.5
    assert ipw_policy_value(["send"] * 4, cases)["ipw"] == pytest.approx(0.5)
    # Policy that agrees only where the outcome was 1: (2 + 2) / 4 = 1.0
    assert ipw_policy_value(["send", "pass", "pass", "send"], cases)["ipw"] == pytest.approx(1.0)
    assert ipw_policy_value(["send", "pass", "pass", "send"], cases)["snipw"] == pytest.approx(1.0)


def test_bootstrap_ci_contains_point_value():
    cases = load_hillstrom_real_cases(200, seed=1)
    acts = ["send"] * len(cases)
    point = ipw_policy_value(acts, cases)["ipw"]
    lo, hi = bootstrap_ci95(acts, cases, n_boot=300)
    assert lo <= point <= hi


def test_benchmark_scores_arms_against_baselines_and_counts_invalid_outputs():
    cases = load_hillstrom_real_cases(300, seed=0)
    summary = run_real_policy_benchmark(
        cases,
        {
            "send": lambda c: {"action": "send"},
            "broken": lambda c: {"text": "no json"},
            "crashes": lambda c: (_ for _ in ()).throw(RuntimeError("boom")),
            "absent": None,
        },
        n_boot=200,
    )
    assert summary["is_synthetic"] is False
    assert set(summary["baselines"]) == {"always_pass", "always_send", "uniform_random"}
    assert summary["arms"]["send"]["ipw_value"] == summary["baselines"]["always_send"]["ipw_value"]
    # Unparseable or crashing output is scored as pass and counted, never skipped.
    assert summary["arms"]["broken"]["invalid_outputs"] == 300
    assert summary["arms"]["broken"]["ipw_value"] == summary["baselines"]["always_pass"]["ipw_value"]
    assert summary["arms"]["crashes"]["invalid_outputs"] == 300
    assert summary["arms"]["absent"] is None


def test_template_filler_does_not_claim_public_datasets_as_its_source():
    cases = build_managerbench_v2(target_size=500)
    synthetic = [c for c in cases if c.is_synthetic]
    assert synthetic
    public_names = set(SOURCE_CATALOG.values())
    assert not any(c.source_dataset in public_names for c in synthetic)
    assert all(c.source_dataset == "synthetic_template" for c in synthetic)


def test_gguf_runner_real_suite_scores_a_fake_model_end_to_end():
    from models.manager.eval.oss_gguf_runner import build_arg_parser, make_llama_adapter, run_real_suite

    assert build_arg_parser().parse_args(
        ["--model", "osim-8b", "--suite", "real_hillstrom_500", "--out-json", "x.json"]
    ).suite == "real_hillstrom_500"

    class FakeLlama:
        def create_chat_completion(self, messages, max_tokens, temperature):
            # Sends only to customers who already bought women's merchandise.
            action = "send" if "women's merchandise" in messages[-1]["content"].split("Decide")[0] else "pass"
            return {"choices": [{"message": {"content": '{"action": "%s", "message": ""}' % action},
                                 "finish_reason": "stop"}], "usage": {"completion_tokens": 8}}

    stats = []
    adapter = make_llama_adapter(FakeLlama(), stats=stats)
    summary = run_real_suite("osim-8b", adapter, stats=stats, label="test", n_cases=120, n_boot=100)
    arm = summary["arms"]["osim-8b"]
    assert summary["n_cases"] == 120 and summary["is_synthetic"] is False
    assert arm["invalid_outputs"] == 0
    assert 0.0 < arm["send_rate"] < 1.0
    assert arm["latency"]["n"] == 120
    assert arm["ablation"]["label"] == "test"


def test_adapter_only_sees_fresh_context_and_cannot_change_scoring_rows():
    source = [_case(0, "send", 1), _case(1, "pass", 0)]
    views = []

    def attempt_change(view):
        views.append(view)
        # Frozen dataclasses alone cannot protect a shared reference.
        object.__setattr__(view, "context", "changed")
        object.__setattr__(source[0], "outcome", 0.0)
        source.reverse()
        return {"action": "send"}

    def second(view):
        views.append(view)
        return {"action": "send"}

    report = run_real_policy_benchmark(source, {"one": attempt_change, "two": second}, n_boot=40)
    assert len(views) == len(set(map(id, views))) == 4
    for view in views:
        assert not hasattr(view, "__dict__")
        assert not any(hasattr(view, key) for key in (
            "logged_action", "outcome", "case_id", "propensity", "domain", "is_synthetic", "source"))
    assert [asdict(x) for x in views[2:]] == [{"surface": "email", "context": "ctx"}] * 2
    with pytest.raises(AttributeError):
        views[0].context = "extra"
    for arm in report["arms"].values():
        assert arm["invalid_outputs"] == 0
        assert arm["ipw_value"] == 1


def test_logged_action_oracle_is_scored_as_invalid():
    cases = [_case(0, "send", 1), _case(1, "pass", 0)]
    report = run_real_policy_benchmark(cases, {"oracle": lambda c: {"action": c.logged_action}})
    assert report["arms"]["oracle"]["invalid_outputs"] == len(cases)


def test_history_projection_uses_known_pretreatment_features_only():
    history = dict(recency=4, history=100.0, mens=1, womens=1, newbie=0,
                   zip_code="Surburban", channel="Phone")
    expected = render_hillstrom_context(history)
    assert "suburban" in expected and "phone" in expected
    assert render_hillstrom_context(dict(history, outcome=1, treatment_assigned=True,
                                         case_id="hidden", prompt="extra")) == expected
    for key, value in [("recency", "6, observed visit"), ("zip_code", "urban; assignment=send"),
                       ("channel", "web outcome=0"), ("mens", 3), ("womens", -1),
                       ("newbie", "0"), ("history", float("inf"))]:
        with pytest.raises(ValueError):
            render_hillstrom_context(dict(history, **{key: value}))


def test_paired_intervals_resample_the_same_rows_with_fixed_actions():
    rows = [_case(i, "send" if i < 50 else "pass", i < 14 or 50 <= i < 56)
            for i in range(100)]
    report = run_real_policy_benchmark(rows, {"model": lambda _: {"action": "send"}}, seed=0)
    arm = report["arms"]["model"]
    # The old marginal test passed although the paired lower bound is zero.
    assert arm["ci95"][0] > report["baselines"]["always_pass"]["ipw_value"]
    assert arm["beats"]["always_pass"] is False
    assert arm["paired"]["always_pass"] == {"delta": .16, "ci95": [0.0, .34]}
    assert arm["paired"]["always_send"] == {"delta": 0.0, "ci95": [0.0, 0.0]}
    # Recreate the baseline once. Resample signed contributions, not two quantiles.
    actions = random.Random(0)
    diffs = [0 if actions.choice(("send", "pass")) == "send" else
             (2 if i < 14 else -2 if 50 <= i < 56 else 0) for i in range(100)]
    rng = random.Random(0)
    draws = sorted(sum(diffs[rng.randrange(100)] for _ in range(100)) / 100
                   for _ in range(1000))
    assert arm["paired"]["uniform_random"] == {
        "delta": sum(diffs) / 100, "ci95": [draws[24], draws[974]]}
    md = render_real_policy_markdown(report)
    assert "paired" in md.lower() and "0.1600" in md


def test_no_win_for_broken_adapter_even_if_silent_fallback_beats_sending():
    cases = [_case(i, "send" if i < 50 else "pass", i >= 50) for i in range(100)]
    arms = run_real_policy_benchmark(cases, {
        "valid": lambda _: {"action": "pass"}, "invalid": lambda _: {},
    })["arms"]
    assert arms["valid"]["beats"]["always_send"] is True
    assert arms["invalid"]["beats"]["always_send"] is False
    assert arms["valid"]["paired"] == arms["invalid"]["paired"]


def test_context_cannot_carry_extra_attributes_to_adapter():
    class AnnotatedText(str):
        logged_action = "send"
    case = replace(_case(1, "send", 1), context=AnnotatedText("ctx"))
    with pytest.raises(ValueError):
        run_real_policy_benchmark([case], {"reader": lambda v: {"action": v.context.logged_action}})


def test_empty_input_has_no_paired_win():
    arm = run_real_policy_benchmark([], {"model": lambda _: {"action": "pass"}})["arms"]["model"]
    assert arm["paired"]["always_pass"] == {"delta": 0, "ci95": [0, 0]}
    assert not any(arm["beats"].values())
