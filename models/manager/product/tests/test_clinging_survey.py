"""TDD tests for Pillar E real-user 3-question clinging-reduction survey store."""
from __future__ import annotations

import pytest


def test_clinging_survey_store_tracks_denominators_distributions_arms_and_excludes_synthetic(tmp_path):
    from models.manager.product.clinging_survey import ClingingSurveyStore

    store = ClingingSurveyStore(str(tmp_path / "survey.sqlite"))

    # 3 real invites (2 treatment, 1 control) + 1 synthetic invite
    store.record_invite("u1", invite_id="inv-1", arm="treatment", app_version="1.12.4", is_synthetic=False)
    store.record_invite("u2", invite_id="inv-2", arm="treatment", app_version="1.12.4", is_synthetic=False)
    store.record_invite("u3", invite_id="inv-3", arm="control", app_version="1.12.4", is_synthetic=False)
    store.record_invite("u-syn", invite_id="inv-syn", arm="treatment", app_version="1.12.4", is_synthetic=True)

    # 2 real responses (1 nonresponse on u2) + 1 synthetic response
    store.record_response(
        "u1",
        invite_id="inv-1",
        overall_clinging_relief=5,
        timing_and_restraint=4,
        understanding_over_time=4,
        adverse_outcome=False,
        is_synthetic=False,
    )
    store.record_response(
        "u3",
        invite_id="inv-3",
        overall_clinging_relief=2,
        timing_and_restraint=3,
        understanding_over_time=2,
        adverse_outcome=True,
        adverse_note="Notification arrived during dinner",
        is_synthetic=False,
    )
    store.record_response(
        "u-syn",
        invite_id="inv-syn",
        overall_clinging_relief=5,
        timing_and_restraint=5,
        understanding_over_time=5,
        is_synthetic=True,
    )

    summary = store.summarize()
    assert summary["is_synthetic_score"] is False
    assert summary["provenance"] == "measured_by_anicca"
    assert summary["n_invited"] == 3
    assert summary["n_responded"] == 2
    assert summary["nonresponse_count"] == 1
    assert summary["response_rate"] == round(2 / 3, 4)
    assert summary["adverse_count"] == 1
    assert summary["questions"]["overall_clinging_relief"]["mean"] == 3.5
    assert summary["questions"]["overall_clinging_relief"]["distribution"]["5"] == 1
    assert summary["questions"]["overall_clinging_relief"]["distribution"]["2"] == 1
    assert summary["by_arm"]["treatment"]["n_invited"] == 2
    assert summary["by_arm"]["treatment"]["n_responded"] == 1
    assert summary["by_arm"]["control"]["n_invited"] == 1
    assert summary["by_arm"]["control"]["n_responded"] == 1

    # Invalid Likert score rejected
    with pytest.raises(ValueError, match="1..5"):
        store.record_response(
            "u2",
            invite_id="inv-2",
            overall_clinging_relief=6,
            timing_and_restraint=3,
            understanding_over_time=3,
        )

    # Withdrawal / deletion removes subject completely
    store.delete_subject("u3")
    after = store.summarize()
    assert after["n_invited"] == 2
    assert after["n_responded"] == 1
    assert after["adverse_count"] == 0
