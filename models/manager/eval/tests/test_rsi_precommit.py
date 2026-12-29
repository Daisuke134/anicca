import json
import secrets
from types import SimpleNamespace

import pytest

from models.manager.eval import forecast_trial as trial, sim_to_real_rsi as rsi
from models.manager.product.tests.test_micro_intervention_loop import T0, _v2_event, ingest


@pytest.fixture
def study(tmp_path, monkeypatch):
    state = SimpleNamespace(version="fixture-study", prior=3, path=tmp_path / "fixture.jsonl", active=True, draw=.01,
                            predictions={"cand_a": .7, "no_send": .4})
    secret = secrets.token_bytes(32)
    def lookup(person, case):
        if state.active and person == "fixture":
            return dict(consent=dict(consent_version=state.version, simulation=True,
                                     research_data=True), history_hash="a"*64,
                        available=True, is_synthetic=False, random_assignment=True,
                        prediction_target="proximal_engagement",
                        prior_turns_count=state.prior)
    def predict(history):
        assert history["prior_turns_count"] == 3
        return state.predictions
    signed = trial.SignedTrial(lookup, predict, lambda: secret, ("cand_a",), "fixture-study")
    key = ("chat", "fixture-policy", "fixture-manager")
    definition = rsi.ForecastDefinition("proximal_engagement", "engagement_0_half_1",
                                        "decision", 1800, trial=signed)
    monkeypatch.setattr(rsi, "REVIEWED_FORECASTS", {key: definition})
    monkeypatch.setattr(trial, "now", lambda: T0)
    monkeypatch.setattr(trial, "SystemRandom", lambda: SimpleNamespace(random=lambda: state.draw))
    state.issue = lambda: trial.issue_decision(state.path, "fixture", "case", *key[:2])
    state.check = lambda: rsi.audit_journal(
        state.path, surface=key[0], policy_version=key[1],
        prediction_target=definition.target, kl_drift=0)
    return state


@pytest.mark.parametrize("draw,sent", [(.01, True), (.99, False)])
def test_both_arms_durable_and_verified(study, draw, sent):
    study.draw = draw
    choice = study.issue()
    row = json.loads(study.path.read_text())
    assert row["treatment_assigned"] is sent
    assert row["chosen_action_id"] == choice["chosen_action_id"]
    assert 0 < row["assigned_probability"] < 1
    assert row["forecast_at"] <= row["decision_point_at"] == T0
    assert study.check()["real_cases"] == 0
    if sent:
        ingest(study.path, "fixture", _v2_event("b"*64, "case", "shown", T0+1, row["delivery_id"]))
    ingest(study.path, "fixture", _v2_event("c"*64, "case", "responded", T0+2, row["delivery_id"]))
    report = study.check()
    assert report["real_cases"] == 1
    assert report["real_mae"] == pytest.approx(.3 if sent else .6)
    study.prior += 1
    assert study.check()["real_cases"] == 1
    study.version = "other-study"
    assert study.check()["real_cases"] == 0
    study.version = "fixture-study"
    study.active = False
    assert study.check()["real_cases"] == 0
    study.active = True
    ingest(study.path, "fixture", _v2_event("d"*64, "other", "consent_revoked", T0+3, None))
    assert study.check()["real_cases"] == 0


@pytest.mark.parametrize("event", ["responded", "consent_revoked"])
def test_no_backfill_or_reenrollment(study, event):
    ingest(study.path, "fixture", _v2_event("a"*64, "case" if event == "responded" else "other",
                                           event, T0, None))
    with pytest.raises(ValueError):
        study.issue()
    assert len(study.path.read_text().splitlines()) == 1


def test_no_unregistered_or_unconsented_trial(study, monkeypatch):
    study.active = False
    with pytest.raises(ValueError):
        study.issue()
    study.active = True
    del study.predictions["no_send"]
    with pytest.raises(ValueError):
        study.issue()
    monkeypatch.setattr(rsi, "REVIEWED_FORECASTS", {})
    with pytest.raises(ValueError):
        study.issue()
    assert not study.path.exists()


def test_repeat_and_tampered_receipts(study):
    study.draw = .99
    study.issue()
    with pytest.raises(ValueError):
        study.issue()
    ingest(study.path, "fixture", _v2_event("a"*64, "case", "responded", T0+1, None))
    assert study.check()["real_cases"] == 1
    original, outcome = study.path.read_text().splitlines()
    for patch in (dict(forecast_mac=None), dict(assigned_probability=.01),
                  dict(forecast_at=T0-1), dict(sim_predictions={"no_send": .99, "cand_a": .7})):
        study.path.write_text(json.dumps(dict(json.loads(original), **patch))+"\n"+outcome+"\n")
        assert study.check()["real_cases"] == 0


def test_revocation_blocks_prediction_and_reserved_receipt(study):
    ingest(study.path, "fixture", _v2_event("a"*64, "other", "consent_revoked", T0, None))
    study.predictions = None  # Any prediction would raise TypeError here.
    with pytest.raises(ValueError, match="revoked"):
        study.issue()
    event = _v2_event("b"*64, "case", "responded", T0, None)
    event["record"]["forecast_mac"] = "forged"
    with pytest.raises(ValueError, match="reserved"):
        ingest(study.path, "fixture", event)


def test_callback_cannot_precede_commit(study):
    study.draw = .99
    study.issue()
    ingest(study.path, "fixture", _v2_event("a"*64, "case", "responded", T0+1, None))
    before, after = study.path.read_text().splitlines(keepends=True)
    study.path.write_text(after + before)
    assert study.check()["real_cases"] == 0


def test_prediction_is_signed_before_random_draw(study, monkeypatch):
    calls = []
    sign = trial._mac
    def signer(registered, row):
        calls.append("assignment" if "chosen_action_id" in row else "prediction")
        return sign(registered, row)
    def draw():
        assert calls[0] == "prediction"
        return .99
    monkeypatch.setattr(trial, "_mac", signer)
    monkeypatch.setattr(trial, "SystemRandom", lambda: SimpleNamespace(random=draw))
    study.issue()
    assert calls[:2] == ["prediction", "assignment"]


@pytest.mark.parametrize("version", ["research-v1-2026-12-11", "other-study"])
def test_reject_unregistered_consent_version(study, version):
    study.version = version
    with pytest.raises(ValueError):
        study.issue()


def test_history_cannot_change_during_draw(study, monkeypatch):
    def draw():
        study.prior += 1
        return .99
    monkeypatch.setattr(trial, "SystemRandom", lambda: SimpleNamespace(random=draw))
    with pytest.raises(ValueError):
        study.issue()
    assert not study.path.read_bytes()
