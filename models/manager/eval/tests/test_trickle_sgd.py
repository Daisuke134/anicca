"""Hand-checked timing examples. No corpus or network required by CI."""
import json
from pathlib import Path

import pytest

from models.manager.eval import trickle_sgd as replay


def turn(value, speaker="USER", service="svc", slot="city", act="INFORM"):
    return {"speaker": speaker, "frames": [{"service": service, "actions": [
        {"act": act, "slot": slot, "canonical_values": [value]}]}]}


def test_only_first_user_disclosure_within_service_and_slot_counts():
    dialogue = {"turns": [turn("skip", "SYSTEM"), turn(" X "), turn("x"),
                          turn("x", service="another"), turn("X", slot="other"),
                          turn("y", act="REQUEST"), turn("  ")]}
    assert replay.first_disclosures(dialogue) == [["1"], [], ["2"], ["3"], [], []]


def test_contrast_old_and_new_f1_and_keep_no_inform_denominator():
    rows = [{"turns": [turn("private-value"), turn("x", act="REQUEST"), turn("b")]},
            {"turns": [turn("x", slot="")]}]
    result = replay.score_dialogues(rows)
    assert result["dialogues"] == 2 and result["eligible"] == 1
    assert result["excluded_no_inform"] == 1 and result["facts"] == 2
    assert result["user_turns"] == 3 and result["after_first"] == 1
    assert "private-value" not in json.dumps(result)
    assert result["schedules"]["oracle"]["f1"] == 1
    first = result["schedules"]["all_first"]
    assert first["precision"] == first["legacy_exact_f1"] == 0.5
    assert first["recall"] == 1 and first["f1"] == pytest.approx(2 / 3)
    assert result["schedules"]["all_last"]["recall"] == 0.5
    assert result == replay.score_dialogues(rows)


def test_micro_average_across_facts_not_dialogues():
    rows = [{"turns": [turn("a"), turn("b"), turn("c")]}, {"turns": [turn("a")]}]
    first = replay.score_dialogues(rows)["schedules"]["all_first"]
    assert first["precision"] == 0.5 and first["recall"] == 1


def test_refuse_unverified_inputs_and_empty_reference():
    with pytest.raises(ValueError, match="SHA-256"):
        replay.run(read=lambda _: b"[]")
    with pytest.raises(ValueError, match="eligible"):
        replay.score_dialogues([{"turns": [turn("x", act="REQUEST")]}])


def test_receipt_matches_h08_and_marks_synthetic_schedules():
    path = Path(replay.__file__).parent / "evidence/trickle_sgd/aggregate.json"
    data = json.loads(path.read_text())
    assert data["is_synthetic_score"] is True
    assert data["source"]["license"] == "CC-BY-SA-4.0"
    assert data["source"]["sha256"] == replay.PINS
    for split, n, facts, early, shuffled in [
        ("dev", 128, 607, 80, 0.403624), ("test", 124, 391, 126, 0.524297),
    ]:
        rows = data["splits"][split]
        assert rows["eligible"] == n and rows["facts"] == facts
        assert rows["schedules"]["all_first"]["legacy_exact_f1"] == pytest.approx(early / facts)
        assert round(rows["schedules"]["shuffle_8101"]["precision"], 6) == shuffled
        assert rows["schedules"]["oracle"]["f1"] == 1
