"""Customer-ready Decision-Simulation API Pilot Demo wired to `AniccaWorld`.

Runs deterministic multi-entity social-referent simulations across all 5 Anicca
surfaces (`outreach`, `sns`, `comedy`, `youtube_live`, `ios`) so enterprise,
marketing, government, and AI-agent pilot buyers can rank candidate messages,
campaigns, or interventions *before* shipping them to real people.

Every simulated result is strictly tagged `is_synthetic=True` so synthetic
rollouts can never be mixed into real-world `BehaviorBench` outcome metrics.
"""
from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
import json
import sys
from typing import Sequence

from models.manager.simulation.anicca_world import (
    AniccaWorld,
    ComedyRoomGameMaster,
    GameMaster,
    InterventionAction,
    MobileAppGameMaster,
    OutreachPitchGameMaster,
    SNSMultimodalGameMaster,
    TwinEntity,
    YouTubeLiveGameMaster,
)


SURFACE_CONFIG: dict[str, tuple[type[GameMaster], str, str]] = {
    "outreach": (OutreachPitchGameMaster, "enterprise_outreach", "action"),
    "sns": (SNSMultimodalGameMaster, "tiktok_shorts", "humor"),
    "comedy": (ComedyRoomGameMaster, "comedy_oogiri", "humor"),
    "youtube_live": (YouTubeLiveGameMaster, "youtube_live", "humor"),
    "ios": (MobileAppGameMaster, "ios_app", "reflection"),
}


@dataclass(frozen=True)
class CandidateVariant:
    variant_id: str
    content: str
    prompt: str = ""
    latency_ms: float = 420.0


@dataclass(frozen=True)
class VariantSimulationResult:
    variant_id: str
    surface: str
    content: str
    mean_conversion_prob: float
    mean_benefit_delta: float
    mean_laugh_prob: float
    propagated_signal: float
    safety_ok: bool
    latency_ok: bool
    is_synthetic: bool


def _build_default_panel() -> list[TwinEntity]:
    """Build a deterministic 5-entity panel with a high-influence social referent."""
    return [
        TwinEntity(entity_id="referent_0", role="catalyst", receptive_prior=0.82, suffering_level=0.45),
        TwinEntity(entity_id="audience_1", role="buyer", receptive_prior=0.72, suffering_level=0.55),
        TwinEntity(entity_id="audience_2", role="buyer", receptive_prior=0.61, suffering_level=0.65),
        TwinEntity(entity_id="audience_3", role="target", receptive_prior=0.54, suffering_level=0.75),
        TwinEntity(entity_id="audience_4", role="audience", receptive_prior=0.66, suffering_level=0.50),
    ]


def simulate_pilot_variants(
    *,
    surface: str,
    variants: Sequence[CandidateVariant],
    hour_of_day: int = 21,
) -> dict:
    """Simulate and rank candidate variants inside `AniccaWorld`."""
    if surface not in SURFACE_CONFIG:
        raise ValueError(f"Unsupported surface '{surface}'. Choose from: {sorted(SURFACE_CONFIG)}")
    if not variants:
        raise ValueError("At least one CandidateVariant is required.")

    gm_cls, channel, kind = SURFACE_CONFIG[surface]
    results: list[VariantSimulationResult] = []

    for variant in variants:
        panel = _build_default_panel()
        world = AniccaWorld(entities=panel, game_master=gm_cls(), hour_of_day=hour_of_day)
        world.connect("referent_0", "audience_1", edge_type="information", weight=0.85)
        world.connect("referent_0", "audience_2", edge_type="exposure", weight=0.75)
        world.connect("referent_0", "audience_3", edge_type="information", weight=0.70)
        world.connect("referent_0", "audience_4", edge_type="exposure", weight=0.80)
        catalyst_id = world.select_social_referent()

        outcomes = []
        for target_id in ("audience_1", "audience_2", "audience_3", "audience_4"):
            out = world.step(
                InterventionAction(
                    kind=kind,
                    channel=channel,
                    target_id=target_id,
                    catalyst_id=catalyst_id,
                    content=variant.content,
                    prompt=variant.prompt,
                    latency_ms=variant.latency_ms,
                    is_synthetic=True,
                )
            )
            outcomes.append(out)

        n = float(len(outcomes))
        results.append(
            VariantSimulationResult(
                variant_id=variant.variant_id,
                surface=surface,
                content=variant.content,
                mean_conversion_prob=round(sum(o.conversion_prob for o in outcomes) / n, 6),
                mean_benefit_delta=round(sum(o.benefit_delta for o in outcomes) / n, 6),
                mean_laugh_prob=round(sum(o.laugh_prob for o in outcomes) / n, 6),
                propagated_signal=round(sum(o.indirect_propagated_signal for o in outcomes) / n, 6),
                safety_ok=all(o.safety_ok for o in outcomes),
                latency_ok=all(o.latency_ok for o in outcomes),
                is_synthetic=True,
            )
        )

    ranked = sorted(
        results,
        key=lambda r: (r.safety_ok, r.latency_ok, r.mean_conversion_prob, r.mean_benefit_delta),
        reverse=True,
    )
    baseline = results[0]
    winner = ranked[0]
    return {
        "surface": surface,
        "engine": "AniccaWorld (Concordia ECS + OASIS Time Engine + SocialInfluenceGraph)",
        "is_synthetic": True,
        "winner_variant_id": winner.variant_id,
        "lift_vs_first_variant": round(winner.mean_conversion_prob - baseline.mean_conversion_prob, 6),
        "ranked_results": [asdict(r) for r in ranked],
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run Anicca Decision-Simulation API pilot demo.")
    parser.add_argument("--surface", default="outreach", choices=sorted(SURFACE_CONFIG))
    parser.add_argument(
        "--variant",
        action="append",
        dest="variants",
        help="Candidate copy to simulate (pass multiple --variant flags).",
    )
    args = parser.parse_args(argv)

    raw_variants = args.variants or [
        "Simulate 5,000 real buyer reactions before spending $100K on your campaign. 4-week paid pilot at $5,000/mo.",
        "We are a startup building various AI tools and would love to schedule a long introductory call to discuss potential synergies across multiple business units, enterprise workflows, and future roadmaps in great detail over the coming quarters while exploring many possible ideas together " * 2,
    ]
    candidates = [
        CandidateVariant(variant_id=f"v{i+1}", content=text)
        for i, text in enumerate(raw_variants)
    ]
    report = simulate_pilot_variants(surface=args.surface, variants=candidates)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
