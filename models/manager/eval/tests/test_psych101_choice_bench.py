"""Tests for psych101_choice_bench (R-07 second real-data suite)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from psych101_choice_bench import (  # noqa: E402
    baseline_predictions,
    cases_from_rows,
    failure_traces,
    parse_transcript,
    run_psych101_benchmark,
)


def _row(exp, part, choices):
    text = "Instructions. " + " ".join(f"You chose <<{c}>>." for c in choices)
    return {"experiment": exp, "participant": part, "text": text}


def test_parse_transcript_uses_last_choice_as_gold():
    ctx, gold, first, n = parse_transcript("Intro <<A>> then <<B>> end")
    assert (gold, first, n) == ("B", "A", 2)
    assert "<<" not in ctx.split("then")[-1]
    assert parse_transcript("only <<A>>") is None


def test_trailing_blank_must_not_expose_the_previous_answer_as_gold():
    assert parse_transcript("Intro <<A>> then <<B>> then <<>>") is None
    assert parse_transcript("Intro <<A>> then <<B>> then << \t\n>>") is None


def test_incomplete_history_does_not_reserve_the_participant():
    rows = [
        _row("e", 1, [" ", "A", "B"]),
        _row("e", 1, ["A", "", "B"]),
        _row("e", 1, ["A", "\u3000", "B"]),
        _row("e", 1, [" C ", "C", " C "]),
    ]
    for row in rows[:-1]:
        assert parse_transcript(row["text"]) is None
    case, = cases_from_rows(rows, n=1)
    assert (case.first_choice, case.gold_choice, case.n_choices) == ("C", "C", 3)
    assert case.context == "Instructions. You chose << C >>. You chose <<C>>. You chose"


def test_cases_round_robin_and_dedup():
    rows = [_row("e1", i, ["A", "A"]) for i in range(10)] + [_row("e2", i, ["B", "C"]) for i in range(10)]
    rows.append(_row("e1", 0, ["A", "A"]))  # duplicate participant
    cases = cases_from_rows(rows, n=10, seed=0)
    assert len(cases) == 10
    assert {c.experiment for c in cases} == {"e1", "e2"}
    assert all(not c.is_synthetic for c in cases)


def test_population_mode_is_leave_one_out():
    rows = [_row("e1", 0, ["X", "A"]), _row("e1", 1, ["X", "A"]), _row("e1", 2, ["X", "B"])]
    cases = cases_from_rows(rows, n=3, seed=0)
    preds = baseline_predictions(cases)["population_mode"]
    by_part = {c.participant: p for c, p in zip(cases, preds)}
    assert by_part["2"] == "a"  # others both chose A
    assert by_part["0"] in ("a", "b")


def test_benchmark_gate_and_failure_traces():
    rows = [_row("e1", i, ["A", "A"]) for i in range(20)]
    cases = cases_from_rows(rows, n=20, seed=0)
    summary = run_psych101_benchmark(
        cases,
        {"visible": lambda c: "A" if "<<A>>" in c.context else "B",
         "oracle": lambda c: c.gold_choice, "broken": lambda c: (_ for _ in ()).throw(RuntimeError())},
        n_boot=100,
    )
    assert summary["baselines"]["population_mode"]["accuracy"] == 1.0
    assert summary["arms"]["visible"]["accuracy"] == 1.0
    assert summary["arms"]["oracle"]["invalid_outputs"] == 20
    assert summary["arms"]["oracle"]["accuracy"] == 0.0
    assert summary["arms"]["broken"]["invalid_outputs"] == 20
    assert summary["arms"]["broken"]["accuracy"] == 0.0
    traces = failure_traces(cases, ["zzz"] * 20, limit=5)
    assert len(traces) == 5 and traces[0]["gold_choice"] == "A"
    assert traces[0]["is_synthetic"] is False
