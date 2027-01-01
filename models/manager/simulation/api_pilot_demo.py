"""R-18 Phase 1: 4-Week Decision-Simulation API Pilot ($5,000/mo) Live AniccaWorld Demo.

Strictly labels all simulation outputs `is_synthetic=True` so pre-deployment
simulation demos are never confused with real consented user outcomes.
"""
from __future__ import annotations

import json
from typing import Any, Mapping, Sequence

from models.manager.simulation.anicca_world import (
    AniccaWorld,
    InterventionAction,
    MobileAppGameMaster,
    OutreachPitchGameMaster,
    TwinEntity,
)

PILOT_OFFER: dict[str, Any] = {
    "name": "4-Week Decision-Simulation API Pilot",
    "price_usd_monthly": 5000,
    "duration_weeks": 4,
    "contract_actions": ["send_message", "pass"],
    "surfaces": ["mobile_app", "social_media", "youtube_live", "outreach_pitch"],
    "api_compatibility": "OpenAI-compatible /v1/chat/completions + /v1/usage metering",
}


def run_pilot_demo() -> dict[str, Any]:
    """Run a deterministic synthetic counterfactual demo across MobileApp & OutreachPitch."""
    app_twins = [
        TwinEntity(entity_id="user_01", role="consumer", suffering_level=0.72, receptive_prior=0.68),
        TwinEntity(entity_id="user_02", role="consumer", suffering_level=0.20, receptive_prior=0.45),
    ]
    app_world = AniccaWorld(entities=app_twins, game_master=MobileAppGameMaster())
    app_send = app_world.step(
        InterventionAction(
            kind="reflection",
            channel="mobile_app",
            target_id="user_01",
            content="Close the thread for tonight and take three slow exhales.",
            latency_ms=420.0,
            is_synthetic=True,
        )
    )
    app_pass = app_world.step(
        InterventionAction(
            kind="none",
            channel="mobile_app",
            target_id="user_01",
            content="",
            latency_ms=0.0,
            is_synthetic=True,
        )
    )

    buyer_twins = [
        TwinEntity(entity_id="buyer_01", role="buyer", suffering_level=0.35, receptive_prior=0.62),
    ]
    outreach_world = AniccaWorld(entities=buyer_twins, game_master=OutreachPitchGameMaster())
    outreach_send = outreach_world.step(
        InterventionAction(
            kind="action",
            channel="outreach_pitch",
            target_id="buyer_01",
            content="Simulate candidate nudges & messaging on digital twins before shipping. 4-week API pilot ($5k/mo) with send-vs-pass receipts.",
            latency_ms=150.0,
            is_synthetic=True,
        )
    )
    outreach_pass = outreach_world.step(
        InterventionAction(
            kind="none",
            channel="outreach_pitch",
            target_id="buyer_01",
            content="",
            latency_ms=0.0,
            is_synthetic=True,
        )
    )

    def _summarize(name: str, send_res: Any, pass_res: Any) -> dict[str, Any]:
        send_net = round(send_res.benefit_delta - send_res.discomfort_delta, 6)
        pass_net = round(pass_res.benefit_delta - pass_res.discomfort_delta, 6)
        return {
            "surface": name,
            "is_synthetic": True,
            "recommended_action": "send" if send_net > pass_net else "pass",
            "send_outcome": {
                "benefit_delta": send_res.benefit_delta,
                "discomfort_delta": send_res.discomfort_delta,
                "conversion_prob": send_res.conversion_prob,
                "net_value": send_net,
            },
            "pass_outcome": {
                "benefit_delta": pass_res.benefit_delta,
                "discomfort_delta": pass_res.discomfort_delta,
                "conversion_prob": pass_res.conversion_prob,
                "net_value": pass_net,
            },
        }

    return {
        "provenance": "synthetic_aniccaworld_demo",
        "is_synthetic": True,
        "pilot_offer": dict(PILOT_OFFER),
        "surfaces": [
            _summarize("mobile_app", app_send, app_pass),
            _summarize("outreach_pitch", outreach_send, outreach_pass),
        ],
    }


def rank_outreach_candidates(
    buyers: Sequence[Mapping[str, Any]],
    drafts: Sequence[Mapping[str, str]],
) -> dict[str, Any]:
    """Pre-simulate candidate outreach drafts against buyer twins via OutreachPitchGameMaster."""
    entities = [
        TwinEntity(
            entity_id=str(b["buyer_id"]),
            role=str(b.get("segment", "buyer")),
            suffering_level=float(b.get("pain_level", 0.4)),
            receptive_prior=float(b.get("receptive_prior", 0.55)),
        )
        for b in buyers
    ]
    world = AniccaWorld(entities=entities, game_master=OutreachPitchGameMaster())
    rankings: list[dict[str, Any]] = []
    for draft in drafts:
        draft_id = str(draft["draft_id"])
        text = str(draft["text"])
        convs: list[float] = []
        discomforts: list[float] = []
        for ent in entities:
            res = world.step(
                InterventionAction(
                    kind="action",
                    channel="outreach_pitch",
                    target_id=ent.entity_id,
                    content=text,
                    latency_ms=0.0,
                    is_synthetic=True,
                )
            )
            convs.append(res.conversion_prob)
            discomforts.append(res.discomfort_delta)
        n = len(entities) or 1
        rankings.append(
            {
                "draft_id": draft_id,
                "char_len": len(text.strip()),
                "mean_conversion_prob": round(sum(convs) / n, 6),
                "mean_discomfort_delta": round(sum(discomforts) / n, 6),
                "net_score": round((sum(convs) - sum(discomforts)) / n, 6),
            }
        )
    rankings.sort(key=lambda r: (-r["net_score"], -r["mean_conversion_prob"], r["draft_id"]))
    return {
        "provenance": "synthetic_outreach_presim",
        "is_synthetic": True,
        "n_buyers": len(entities),
        "rankings": rankings,
    }


if __name__ == "__main__":
    print(json.dumps(run_pilot_demo(), indent=2, ensure_ascii=False))
