"""Synthetic, offline storage checks. No application telemetry or network."""
import pytest
from models.manager.product.clinging_survey import ClingingSurveyStore

@pytest.fixture
def store(tmp_path):
    s = ClingingSurveyStore(str(tmp_path / "private.db"))
    yield s
    s._conn.close()


def invite(s, **options):
    s.record_invite("fixture", invite_id="test", **options)


def reply(s, subject="fixture", score=3, **options):
    s.record_response(subject, invite_id="test", overall_clinging_relief=score,
                      timing_and_restraint=4, understanding_over_time=2, **options)


def test_orphan_rejected(store):
    with pytest.raises(ValueError):
        reply(store)
    assert store.summarize()["n_responded"] == 0


def test_other_owner_rejected(store):
    invite(store)
    with pytest.raises(ValueError):
        reply(store, subject="other")
    assert store.summarize()["n_responded"] == 0


def test_synthetic_mismatch_rejected(store):
    invite(store, is_synthetic=True)
    with pytest.raises(ValueError):
        reply(store, is_synthetic=False)


def test_same_invitation_cannot_be_reassigned(store):
    invite(store, arm="control")
    invite(store, arm="control")
    reply(store)
    with pytest.raises(ValueError):
        invite(store, arm="treatment")
    with pytest.raises(ValueError):
        store.record_invite("other", invite_id="test")
    assert store.summarize()["by_arm"]["control"]["n_responded"] == 1


def test_same_response_replay_preserves_timestamp_and_rejects_edits(store):
    invite(store)
    reply(store)
    row = store._conn.execute("SELECT * FROM survey_responses").fetchone()
    reply(store)
    assert store._conn.execute("SELECT * FROM survey_responses").fetchone() == row
    with pytest.raises(ValueError):
        reply(store, score=5)


def test_erasure_then_late_response_rejected(store):
    invite(store)
    reply(store)
    store.delete_subject("fixture")
    with pytest.raises(ValueError):
        reply(store)
    assert store.summarize()["n_responded"] == 0


def test_uninvited_or_wrong_subject_legacy_rows_excluded(store):
    invite(store)
    with store._conn:
        for key in ["test", "unknown"]:
            store._conn.execute("INSERT INTO survey_responses VALUES (?, 'other', 4, 3, 2, 0, '', 0, 1)", (key,))
    summary = store.summarize()
    assert summary["n_invited"] == 1
    assert summary["n_responded"] == 0
    assert summary["response_rate"] == 0
    with pytest.raises(ValueError):
        store.record_invite("other", invite_id="unknown")


def test_no_denominator(store):
    assert store.summarize()["response_rate"] is None


def test_malformed_flags_rejected(store):
    with pytest.raises(ValueError):
        invite(store, is_synthetic=None)
    invite(store)
    with pytest.raises(ValueError):
        reply(store, is_synthetic=None)
    with pytest.raises(ValueError):
        reply(store, adverse_outcome="false")
