import json
from dataclasses import replace

import pytest

from models.manager.eval.psych101_choice_bench import cases_from_rows
from models.manager.eval.psych101_history_model import (
    candidates, split_rows, summarize, verify_sample,
)


def row(participant, text, experiment="task"):
    return dict(participant=participant, experiment=experiment, text=text)


def test_same_id_other_study_and_same_prefix_excluded():
    held = row("p", "cue <<A>> now <<B>>")
    other = row("q", "different <<B>> now <<A>>")
    rows = [held, dict(held, participant="s", text="cue <<A>> now <<C>>"),
            dict(other, participant="p", experiment="another"), other, other]
    train = split_rows(rows, cases_from_rows([held], 1))
    assert [c.participant for c in train] == ["q"]


def test_only_visible_choices_and_invariant_to_renaming():
    a = candidates("first <<K>> then <<D>> end <<K>> then")
    b = candidates("first <<B>> then <<A>> end <<B>> then")
    assert list(a) == ["K", "D"]
    assert list(a.values()) == list(b.values())
    with pytest.raises(ValueError):
        candidates("no prior choices")


def test_failure_receipt_no_raw_transcript_or_id_and_strict_gate():
    cases = cases_from_rows([row("private-id", "private-text <<X>> <<Y>>")], 1)
    result = summarize(cases, ["X"])
    assert "private-" not in json.dumps(result)
    assert result["last_choice_repeat"]["accuracy"] == 0
    assert result["passed_history_gate"] is False
    assert len(result["misses"]) == 1
    assert summarize([replace(cases[0], gold_choice="X")], ["X"])["passed_history_gate"] is False


def test_source_drift_fails_closed():
    with pytest.raises(ValueError):
        verify_sample({"sampled_bytes_sha256": "bad hash"})


def test_fit_and_predict_accept_only_visible_history():
    pytest.importorskip("sklearn")
    from models.manager.eval.psych101_history_model import fit, predict

    contexts = ["cue <<X>> now <<Y>> end <<Y>>", "cue <<A>> now <<B>> end <<A>>"]
    model = fit(cases_from_rows([row(str(i), ctx) for i, ctx in enumerate(contexts)], 2))
    assert predict(model, "cue <<V>> now <<T>> end") in {"V", "T"}


def test_replay_matches_ordered_failures_and_per_study_counts():
    from models.manager.eval import psych101_history_model as history

    cases = cases_from_rows([row(str(i), f"case {i} <<A>> <<B>>") for i in range(2)], 2)
    run = dict(summarize(cases, ["A", "A"]), n_train=3)
    archive = dict(run, other_baselines={})
    assert history.matches_archive(run, archive)
    assert not history.matches_archive(dict(run, misses=run["misses"][::-1]), archive)
    assert not history.matches_archive(dict(run, by_experiment={}), archive)
    assert not history.matches_archive(dict(run, n_train=4), archive)
