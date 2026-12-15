"""TDD tests for R-18 Phase 1 Decision-Simulation API Pilot demo & outreach ranker."""
from __future__ import annotations

import json


def test_run_pilot_demo_returns_strictly_synthetic_structured_comparison():
    from models.manager.simulation.api_pilot_demo import run_pilot_demo

    res = run_pilot_demo()
    assert res["is_synthetic"] is True
    assert res["provenance"] == "synthetic_aniccaworld_demo"
    assert res["pilot_offer"]["price_usd_monthly"] == 5000
    assert res["pilot_offer"]["duration_weeks"] == 4
    assert len(res["surfaces"]) == 2
    for surf in res["surfaces"]:
        assert surf["is_synthetic"] is True
        assert surf["recommended_action"] in {"send", "pass"}
        assert "send_outcome" in surf and "pass_outcome" in surf


def test_rank_outreach_candidates_scores_concise_draft_above_bloated_draft():
    from models.manager.simulation.api_pilot_demo import rank_outreach_candidates

    buyers = [
        {"buyer_id": "b1", "segment": "consumer_app", "receptive_prior": 0.65},
        {"buyer_id": "b2", "segment": "ai_agent_startup", "receptive_prior": 0.55},
    ]
    drafts = [
        {
            "draft_id": "concise_receipt",
            "text": "Simulate your onboarding and nudge copy on digital twins before shipping. 4-week API pilot ($5k/mo) with counterfactual send-vs-pass receipts.",
        },
        {
            "draft_id": "bloated_wall",
            "text": "A" * 420,
        },
    ]
    ranked = rank_outreach_candidates(buyers, drafts)
    assert ranked["is_synthetic"] is True
    assert ranked["n_buyers"] == 2
    assert len(ranked["rankings"]) == 2
    assert ranked["rankings"][0]["draft_id"] == "concise_receipt"
    assert ranked["rankings"][0]["mean_conversion_prob"] > ranked["rankings"][1]["mean_conversion_prob"]
    # CLI JSON serializable
    json.dumps(ranked)
