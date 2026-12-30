import pytest

from models.manager.eval import sim_to_real_rsi as rsi


def pairs(n=50):
    return [rsi.SimRealPair(str(i), .5, .5, False) for i in range(n)]


def test_duplicate_id_cannot_fill_minimum_or_hide_withdrawal():
    p = pairs()
    report = rsi.audit_sim_to_real_and_rsi([p[0]] * 50, kl_drift=0)
    assert report["real_cases"] == 0
    assert not report["medium_slow_rsi_allowed"]
    assert rsi.audit_sim_to_real_and_rsi(p+[rsi.SimRealPair("1", .5, .5, False, withdrawn=True)], kl_drift=0)["real_cases"] == 49


def test_unverified_or_ineligible_pairs_excluded():
    p = [rsi.SimRealPair("x", .5, .5), rsi.SimRealPair("y", .5, .5, 0),
         rsi.SimRealPair("z", .5, .5, False, mature=False), rsi.SimRealPair("a", .5, .5, False, withdrawn=True)]
    result = rsi.audit_sim_to_real_and_rsi(p, kl_drift=0)
    assert result["real_cases"] == 0 and result["real_mae"] is None


@pytest.mark.parametrize("value", [True, -1, 10, float("nan"), float("inf"), None])
def test_wrong_scale(value):
    r = rsi.audit_sim_to_real_and_rsi(pairs(49)+[rsi.SimRealPair('x',value,value,False)], kl_drift=0)
    assert r["real_cases"] == 49 and not r["medium_slow_rsi_allowed"]


def test_thresholds_only_tighten_and_report_the_right_gate():
    r = rsi.audit_sim_to_real_and_rsi(pairs(1), kl_drift=0, min_real_cases=1)
    assert not r["medium_slow_rsi_allowed"]
    p = [rsi.SimRealPair(str(i), 1, .5, False) for i in range(50)]
    assert rsi.audit_sim_to_real_and_rsi(p, kl_drift=0, max_mae=1)["blocker"] == 'mae_exceeded'
    assert rsi.audit_sim_to_real_and_rsi(pairs(), kl_drift=.1, max_kl_drift=1)["blocker"] == 'drift_exceeded'
    assert rsi.audit_sim_to_real_and_rsi(pairs(), kl_drift=.08)["medium_slow_rsi_allowed"]
    with pytest.raises(ValueError):
        rsi.audit_sim_to_real_and_rsi(pairs(), kl_drift=float('nan'))


def register_fixture(monkeypatch, policy, target):
    definition = rsi.ForecastDefinition(target, "unit_rating", "decision", 1800)
    monkeypatch.setattr(rsi, "REVIEWED_FORECASTS", {("chat", policy, "manager-v3"): definition})


def test_journal_uses_mature_executed_action_and_named_target_only(monkeypatch):
    from models.manager.product import export_cases
    register_fixture(monkeypatch, "v1", "participant_benefit")
    good = dict(backend="manager-v3", fallback=False, surface="chat", policy_version="v1", schema_version="v2", person_id="hidden",
                treatment_assigned=False, chosen_action_id="no_send", outcome_status="control_observed",
                sim_predictions={"no_send": .5, "joke": .1}, is_synthetic=False,
                proximal_engagement=0, participant_benefit=.5)
    rows = [good, dict(good, benefit_conflict=True), dict(good, outcome_status="window_open"), dict(good, participant_benefit=None),
            dict(good, policy_version='v2'), dict(good, surface='live'), dict(good, is_synthetic=True),
            dict(good, outcome_status="delivery_unconfirmed"),
            dict(good, treatment_assigned=True, chosen_action_id='joke', outcome_status='responded_in_window')]
    def export(path, **kw):
        assert kw.get('include_synthetic', False) is False
        return {"cases":[dict(x,case_id=str(i)) for i,x in enumerate(rows)]}
    monkeypatch.setattr(export_cases, "export_journal_cases", export)
    report = rsi.audit_journal('test',surface='chat',policy_version='v1',prediction_target='participant_benefit',kl_drift=.01)
    assert report['real_cases']==2 and report['real_mae']==.2
    assert 'hidden' not in str(report)


def test_integrated_v2_linkage_and_revocation(tmp_path, monkeypatch):
    register_fixture(monkeypatch, "manager-v3-dev", "participant_benefit")
    from models.manager.product.tests.test_micro_intervention_loop import (
        T0, _v2_decision, _v2_event, ingest,
    )
    journal = tmp_path / "fixture.jsonl"
    kwargs = dict(surface="chat", policy_version="manager-v3-dev",
                  prediction_target="participant_benefit", kl_drift=.01)
    for user, synthetic in (("fixture-a", False), ("fixture-b", True)):
        ingest(journal, user, _v2_decision("a"*64, "sent", is_synthetic=synthetic))
        ingest(journal, user, _v2_event("b"*64, "sent", "notification_delivered",
                                        T0 + 5, is_synthetic=synthetic))
        ingest(journal, user, _v2_event("c"*64, "sent", "benefit_check",
                                        T0 + 300, benefit_score=.8, is_synthetic=synthetic))
    report = rsi.audit_journal(journal, **kwargs)
    assert report["real_cases"] == 1 and report["real_mae"] == .18
    ingest(journal, "fixture-a", _v2_event("d"*64, "sent", "consent_revoked", T0 + 400))
    assert rsi.audit_journal(journal, **kwargs)["real_cases"] == 0


def test_exposure_audit_cannot_reuse_an_assignment_rating(monkeypatch):
    from models.manager.product import export_cases
    send = dict(backend="manager-v3", fallback=False, surface="chat", policy_version="v1", schema_version="v2", person_id="a",
                treatment_assigned=True, chosen_action_id="joke", outcome_status="responded_in_window",
                sim_predictions={"no_send": .5, "joke": .1}, is_synthetic=False,
                participant_benefit=.1)
    rows = [dict(send, delivery_confirmed=True, post_exposure_benefit=None) for _ in range(50)]
    rows.extend([send, dict(send, post_exposure_benefit=.1),
                 dict(send, delivery_confirmed=1, post_exposure_benefit=.1),
                 dict(send, delivery_confirmed=True, post_exposure_benefit=.5,
                      treatment_assigned=False, chosen_action_id="no_send", outcome_status="control_observed")])
    def export(*args, **kw):
        return {"cases": [dict(row, case_id=str(i)) for i, row in enumerate(rows)]}
    monkeypatch.setattr(export_cases, "export_journal_cases", export)
    def check(target):
        register_fixture(monkeypatch, "v1", target)
        return rsi.audit_journal("test", surface="chat", policy_version="v1",
                                 prediction_target=target, kl_drift=.01)
    assert check("participant_benefit")["benefit_window"] == "assignment"
    missing = check("post_exposure_benefit")
    assert missing["real_cases"] == 0 and not missing["medium_slow_rsi_allowed"]
    rows.append(dict(send, delivery_confirmed=True, post_exposure_benefit=.7))
    actual = check("post_exposure_benefit")
    assert actual["benefit_window"] == "confirmed_sends_after_delivery"
    assert actual["real_cases"] == 1 and actual["real_mae"] == .6


def test_caller_cannot_relabel_unregistered_predictions(monkeypatch):
    from models.manager.product import export_cases
    row = dict(surface="chat", policy_version="v13-chat-companion", schema_version="v2",
               person_id="private", treatment_assigned=True, chosen_action_id="chat_reply",
               outcome_status="responded_in_window", sim_predictions={"chat_reply": .8},
               is_synthetic=False, participant_benefit=.8, backend="fixture", fallback=False)
    monkeypatch.setattr(export_cases, "export_journal_cases",
                        lambda *_, **kw: {"cases": [dict(row, case_id=str(i)) for i in range(50)]})
    r = rsi.audit_journal("x", surface="chat", policy_version=row["policy_version"],
                          prediction_target="participant_benefit", kl_drift=.01)
    assert r["real_cases"] == 0 and not r["medium_slow_rsi_allowed"]
    assert not r["fast_rsi_allowed"]
    assert r["unverified_definition"] == 50 and "private" not in str(r)


@pytest.mark.parametrize("mismatch", [
    {"target": "proximal_engagement"}, {"window_sec": 1209600}, {"window_sec": 1800.0},
    {"scale": "visit_probability"}, {"origin": "delivery"}, {"origin": "after_outcome"},
])
def test_forecast_contract_must_match_observation(monkeypatch, mismatch):
    from dataclasses import replace
    from models.manager.product import export_cases
    row = dict(surface="chat", policy_version="v1", schema_version="v2", person_id="a",
               treatment_assigned=True, chosen_action_id="joke", outcome_status="responded_in_window",
               sim_predictions={"joke": .1}, is_synthetic=False, participant_benefit=.1,
               backend="test", fallback=False)
    key = ("chat", "v1", "test")
    valid = rsi.ForecastDefinition("participant_benefit", "unit_rating", "decision", 1800)
    registry = {key: replace(valid, **mismatch)}
    monkeypatch.setattr(rsi, "REVIEWED_FORECASTS", registry)
    rows = [row, dict(row, backend="other"), dict(row, fallback=True), dict(row, fallback=None)]
    monkeypatch.setattr(export_cases, "export_journal_cases",
                        lambda *_, **kw: {"cases": [dict(x, case_id=str(i)) for i, x in enumerate(rows)]})
    def audit():
        return rsi.audit_journal("x", surface="chat", policy_version="v1",
                                 prediction_target="participant_benefit", kl_drift=.01)
    assert audit()["unverified_definition"] == 4
    registry[key] = valid
    assert audit()["real_cases"] == 1 and audit()["unverified_definition"] == 3
    registry["chat", "v1", "other"] = valid
    assert audit()["real_cases"] == 0


def test_mature_control_rating_is_independent_of_engagement(tmp_path, monkeypatch):
    from models.manager.product.tests.test_micro_intervention_loop import (
        T0, _v2_decision, _v2_event, ingest,
    )
    register_fixture(monkeypatch, "manager-v3-dev", "participant_benefit")
    journal = tmp_path / "fixture.jsonl"
    ingest(journal, "owner", _v2_decision(
        "a"*64, "control", treatment_assigned=False, assigned_probability=.3,
        chosen_action_id="no_send", delivery_id=None, is_synthetic=False))
    ingest(journal, "owner", _v2_event(
        "b"*64, "control", "benefit_check", T0 + 20, delivery_id=None, benefit_score=0))
    kwargs = dict(surface="chat", policy_version="manager-v3-dev",
                  prediction_target="participant_benefit", kl_drift=.01)
    from models.manager.product.export_cases import export_journal_cases
    row, = export_journal_cases(journal)["cases"]
    assert row["outcome_status"] == "control_unobserved"
    assert row["proximal_engagement"] is None
    report = rsi.audit_journal(journal, **kwargs)
    assert report["real_cases"] == 1 and report["real_mae"] == .25
    ingest(journal, "owner", _v2_event(
        "d"*64, "control", "dismissed", T0 + 50, delivery_id=None))
    observed, = export_journal_cases(journal)["cases"]
    assert observed["outcome_status"] == "control_observed"
    assert observed["proximal_engagement"] == 0
    ingest(journal, "owner", _v2_event(
        "c"*64, "control", "consent_revoked", T0 + 100, delivery_id=None))
    assert rsi.audit_journal(journal, **kwargs)["real_cases"] == 0


def test_conflicting_latest_ratings_do_not_depend_on_input_order():
    from models.manager.product.export_cases import _v2_outcome

    decision = dict(decision_point_at=1, treatment_assigned=True)
    delivered = dict(event="shown", observed_at=2)
    ratings = [dict(event="benefit_check", observed_at=3, benefit_score=v) for v in (0, 1)]
    for order in (ratings, ratings[::-1]):
        result = _v2_outcome(decision, [delivered, *order], 100, 30)
        assert result["participant_benefit"] is None
        assert result["post_exposure_benefit"] is None
        assert result["benefit_conflict"]
    later = dict(ratings[0], observed_at=4)
    result = _v2_outcome(decision, [delivered, *ratings, later], 100, 30)
    assert not result["benefit_conflict"]
    assert result["participant_benefit"] == result["post_exposure_benefit"] == 0
