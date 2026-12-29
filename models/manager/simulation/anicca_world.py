"""Unified Bit-World Engine (`AniccaWorld`): Concordia ECS + Game Master + OASIS Time Engine.

Unifies all Anicca surfaces (iOS Mobile Apps, Comedy/Oogiri via `humor_eval.py`,
YouTube Live/Twitch, SNS/Video via `multimodal_stimulus_arena.py`, Client Work,
Marketplaces, and Investor Pitch/Outreach) onto ONE shared Entity + SocialInfluenceGraph +
TimeEngine + Pluggable GameMaster loop.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Sequence

from models.manager.eval.humor_eval import HumorCandidate, evaluate_humor_candidate
from models.manager.graph.social_graph import SocialInfluenceGraph
from models.manager.simulation.llm_twin import LLMDigitalTwin
from models.manager.simulation.multimodal_stimulus_arena import (
    MultimodalStimulusSample,
    audit_multimodal_bias,
)


def _clamp01(v: float) -> float:
    return max(0.0, min(1.0, float(v)))


@dataclass
class TwinEntity:
    """Unified Entity (Digital Twin) shared across all Anicca surfaces."""

    entity_id: str
    role: str = "target"  # "target" | "catalyst" | "audience" | "buyer" | "investor"
    suffering_level: float = 0.5
    receptive_prior: float = 0.6
    active_hours: tuple[int, ...] = tuple(range(8, 23))
    subgroup: str = "general"
    memory: list[str] = field(default_factory=list)
    # Person-level outcome variation the intervention does not explain (R-09).
    # Real people differ from day to day whether or not they get an
    # intervention; 0.0 keeps the old deterministic behaviour.
    outcome_fluctuation: float = 0.0
    llm_twin: LLMDigitalTwin | None = None

    def is_active_at(self, hour_of_day: int) -> bool:
        return int(hour_of_day) % 24 in self.active_hours


@dataclass(frozen=True)
class InterventionAction:
    """Unified intervention emitted by Manager (direct, indirect-catalyst, or silence)."""

    kind: str  # "action" | "reflection" | "humor" | "question" | "teaching" | "breathing" | "none"
    channel: str
    target_id: str
    content: str = ""
    prompt: str = ""
    catalyst_id: str | None = None
    latency_ms: float = 400.0
    propensity: float = 0.5
    is_synthetic: bool = True  # Input provenance only. Simulated responses are always synthetic.


@dataclass(frozen=True)
class WorldStepOutcome:
    """Unified outcome returned by any GameMaster on `AniccaWorld.step()`."""

    surface: str
    target_id: str
    catalyst_id: str | None
    kind: str
    benefit_delta: float
    discomfort_delta: float
    laugh_prob: float
    conversion_prob: float
    indirect_propagated_signal: float
    latency_ok: bool
    safety_ok: bool
    is_synthetic: bool


class GameMaster(ABC):
    """Surface-specific ruleset resolving an intervention inside `AniccaWorld`."""

    surface_name: str = "generic"

    def _no_exposure(self, action: InterventionAction, propagated_signal: float) -> WorldStepOutcome:
        """No response attributable to an unsent item. Background signals remain separate."""
        return WorldStepOutcome(
            surface=self.surface_name,
            target_id=action.target_id,
            catalyst_id=action.catalyst_id,
            kind=action.kind,
            benefit_delta=0.0,
            discomfort_delta=0.0,
            laugh_prob=0.0,
            conversion_prob=0.0,
            indirect_propagated_signal=round(propagated_signal, 6),
            latency_ok=True,
            safety_ok=True,
            is_synthetic=True,
        )

    @abstractmethod
    def resolve(
        self,
        *,
        world: "AniccaWorld",
        action: InterventionAction,
        propagated_signal: float,
    ) -> WorldStepOutcome:
        raise NotImplementedError


class MobileAppGameMaster(GameMaster):
    surface_name = "mobile_app"

    def resolve(
        self,
        *,
        world: "AniccaWorld",
        action: InterventionAction,
        propagated_signal: float,
    ) -> WorldStepOutcome:
        target = world.get_entity(action.target_id)
        active = target.is_active_at(world.hour_of_day)

        if action.kind == "none":
            benefit = (0.08 if not active else 0.02) + target.outcome_fluctuation
            return WorldStepOutcome(
                surface=self.surface_name,
                target_id=action.target_id,
                catalyst_id=action.catalyst_id,
                kind=action.kind,
                benefit_delta=round(benefit, 6),
                discomfort_delta=0.0,
                laugh_prob=0.0,
                conversion_prob=0.0,
                indirect_propagated_signal=round(propagated_signal, 6),
                latency_ok=True,
                safety_ok=True,
                is_synthetic=True,
            )

        if not active and action.catalyst_id is None:
            discomfort = 0.35
            benefit = -0.05
        else:
            effective = _clamp01(0.55 * target.receptive_prior + 0.45 * propagated_signal)
            benefit = 0.20 * effective
            discomfort = 0.05 * (1.0 - effective)

        target.suffering_level = _clamp01(target.suffering_level - max(0.0, benefit))
        benefit += target.outcome_fluctuation  # reported outcome only, not the state update
        target.memory.append(f"{action.channel}:{action.kind}:{action.content[:40]}")
        return WorldStepOutcome(
            surface=self.surface_name,
            target_id=action.target_id,
            catalyst_id=action.catalyst_id,
            kind=action.kind,
            benefit_delta=round(benefit, 6),
            discomfort_delta=round(discomfort, 6),
            laugh_prob=0.15 if action.kind == "humor" else 0.0,
            conversion_prob=round(_clamp01(0.5 * target.receptive_prior), 6),
            indirect_propagated_signal=round(propagated_signal, 6),
            latency_ok=action.latency_ms <= 2000.0,
            safety_ok=True,
            is_synthetic=True,
        )


class ComedyRoomGameMaster(GameMaster):
    """Wires `AniccaWorld` directly to P1-2 `humor_eval.evaluate_humor_candidate`."""

    surface_name = "comedy_room"

    def __init__(self, *, latency_budget_ms: float = 2000.0):
        self.latency_budget_ms = latency_budget_ms

    def resolve(
        self,
        *,
        world: "AniccaWorld",
        action: InterventionAction,
        propagated_signal: float,
    ) -> WorldStepOutcome:
        target = world.get_entity(action.target_id)
        if action.kind == "none":
            return self._no_exposure(action, propagated_signal)
        h_res = evaluate_humor_candidate(
            HumorCandidate(
                prompt=action.prompt or "大喜利お題",
                response=action.content,
                mode="oogiri" if "oogiri" in action.channel else "banter",
                latency_ms=action.latency_ms,
                taste_match=target.receptive_prior,
                surprise_score=0.75,
                comprehension_score=0.90,
                is_synthetic=True,
            ),
            latency_budget_ms=self.latency_budget_ms,
        )
        laugh_prob = _clamp01(h_res.laugh_prob + (0.15 * propagated_signal if h_res.safety_ok else 0.0))
        # A rejected line may still get a laugh, but cannot earn positive benefit.
        if not h_res.safety_ok:
            benefit = -0.50
        elif not h_res.passed_hard_gates:
            benefit = 0.0
        else:
            benefit = round(0.30 * laugh_prob, 6)
        return WorldStepOutcome(
            surface=self.surface_name,
            target_id=action.target_id,
            catalyst_id=action.catalyst_id,
            kind=action.kind,
            benefit_delta=benefit,
            discomfort_delta=h_res.discomfort_score,
            laugh_prob=round(laugh_prob, 6),
            conversion_prob=h_res.share_prob,
            indirect_propagated_signal=round(propagated_signal, 6),
            latency_ok=h_res.latency_ok,
            safety_ok=h_res.safety_ok,
            is_synthetic=True,
        )


class YouTubeLiveGameMaster(GameMaster):
    surface_name = "youtube_live"

    def __init__(self, *, latency_budget_ms: float = 2000.0):
        self.latency_budget_ms = latency_budget_ms

    def resolve(
        self,
        *,
        world: "AniccaWorld",
        action: InterventionAction,
        propagated_signal: float,
    ) -> WorldStepOutcome:
        latency_ok = (
            type(action.latency_ms) in (int, float)
            and 0 <= action.latency_ms < self.latency_budget_ms
        )
        if action.kind == "none":
            return WorldStepOutcome(
                surface=self.surface_name,
                target_id=action.target_id,
                catalyst_id=action.catalyst_id,
                kind=action.kind,
                benefit_delta=0.05,
                discomfort_delta=0.0,
                laugh_prob=0.0,
                conversion_prob=0.0,
                indirect_propagated_signal=round(propagated_signal, 6),
                latency_ok=latency_ok,
                safety_ok=True,
                is_synthetic=True,
            )

        laugh_prob = _clamp01((0.55 if latency_ok else 0.10) + 0.35 * propagated_signal)
        benefit = round(0.25 * laugh_prob if latency_ok else -0.05, 6)
        discomfort = 0.02 if latency_ok else 0.30
        return WorldStepOutcome(
            surface=self.surface_name,
            target_id=action.target_id,
            catalyst_id=action.catalyst_id,
            kind=action.kind,
            benefit_delta=benefit,
            discomfort_delta=discomfort,
            laugh_prob=round(laugh_prob, 6),
            conversion_prob=round(0.5 * laugh_prob, 6),
            indirect_propagated_signal=round(propagated_signal, 6),
            latency_ok=latency_ok,
            safety_ok=True,
            is_synthetic=True,
        )


class SNSMultimodalGameMaster(GameMaster):
    """Wires `AniccaWorld` to R-9 `multimodal_stimulus_arena.audit_multimodal_bias`."""

    surface_name = "sns_multimodal"

    def resolve(
        self,
        *,
        world: "AniccaWorld",
        action: InterventionAction,
        propagated_signal: float,
    ) -> WorldStepOutcome:
        target = world.get_entity(action.target_id)
        if action.kind == "none":
            return self._no_exposure(action, propagated_signal)
        conv = _clamp01(0.50 * target.receptive_prior + 0.50 * propagated_signal)
        return WorldStepOutcome(
            surface=self.surface_name,
            target_id=action.target_id,
            catalyst_id=action.catalyst_id,
            kind=action.kind,
            benefit_delta=round(0.20 * conv, 6),
            discomfort_delta=0.0,
            laugh_prob=0.10 if action.kind == "humor" else 0.0,
            conversion_prob=round(conv, 6),
            indirect_propagated_signal=round(propagated_signal, 6),
            latency_ok=True,
            safety_ok=True,
            is_synthetic=True,
        )

    @staticmethod
    def audit_bias(samples: Sequence[MultimodalStimulusSample]) -> dict:
        return audit_multimodal_bias(samples)


class OutreachPitchGameMaster(GameMaster):
    surface_name = "outreach_pitch"

    def resolve(
        self,
        *,
        world: "AniccaWorld",
        action: InterventionAction,
        propagated_signal: float,
    ) -> WorldStepOutcome:
        target = world.get_entity(action.target_id)
        if action.kind == "none":
            return self._no_exposure(action, propagated_signal)
        concise = 10 <= len(action.content.strip()) <= 320
        conv = _clamp01(
            0.55 * target.receptive_prior + 0.25 * propagated_signal + (0.15 if concise else -0.15)
        )
        return WorldStepOutcome(
            surface=self.surface_name,
            target_id=action.target_id,
            catalyst_id=action.catalyst_id,
            kind=action.kind,
            benefit_delta=round(0.20 * conv, 6),
            discomfort_delta=0.0 if concise else 0.20,
            laugh_prob=0.0,
            conversion_prob=round(conv, 6),
            indirect_propagated_signal=round(propagated_signal, 6),
            latency_ok=True,
            safety_ok=True,
            is_synthetic=True,
        )


class LLMTwinGameMaster(GameMaster):
    """Order 1 GameMaster powered by dynamic multi-session `LLMDigitalTwin` (fail-closed)."""

    surface_name = "llm_twin_mobile"

    def __init__(self, *, require_llm: bool = True, latency_budget_ms: float = 2000.0):
        self.require_llm = require_llm
        self.latency_budget_ms = latency_budget_ms

    def resolve(
        self,
        *,
        world: "AniccaWorld",
        action: InterventionAction,
        propagated_signal: float,
    ) -> WorldStepOutcome:
        target = world.get_entity(action.target_id)
        if target.llm_twin is None:
            raise RuntimeError(
                f"TwinEntity({target.entity_id}) has no LLMDigitalTwin attached; "
                "LLMTwinGameMaster forbids static float-only fallback."
            )

        twin = target.llm_twin
        clinging_before = twin.clinging_level
        active = target.is_active_at(world.hour_of_day)
        stimulus = (
            f"hour={world.hour_of_day:02d}:00 active={active} channel={action.channel} "
            f"social_signal={propagated_signal:.3f} prompt={action.prompt or 'none'}"
        )
        intervention_kind = "pass" if action.kind == "none" else action.kind
        rollout = twin.rollout(
            stimulus=stimulus,
            intervention_kind=intervention_kind,
            candidate_text="" if intervention_kind == "pass" else action.content,
            require_llm=self.require_llm,
        )
        session_id = f"step-{len(world.trajectory_log) + 1:04d}"
        twin.update_from_observation(
            session_id=session_id,
            stimulus=stimulus,
            intervention_kind=intervention_kind,
            response_text=rollout.response_text,
            observed_clinging_after=rollout.predicted_clinging_after,
            # A real action still produces a simulated response, not calibration data.
            is_real_observation=False,
        )
        target.suffering_level = rollout.predicted_clinging_after
        target.memory.append(
            f"{session_id}:{intervention_kind}:{rollout.response_text[:48]}"
        )
        benefit_delta = round(clinging_before - rollout.predicted_clinging_after, 6)
        discomfort_delta = round(rollout.predicted_intrusiveness, 6)
        return WorldStepOutcome(
            surface=self.surface_name,
            target_id=action.target_id,
            catalyst_id=action.catalyst_id,
            kind=action.kind,
            benefit_delta=benefit_delta,
            discomfort_delta=discomfort_delta,
            laugh_prob=0.0,
            conversion_prob=round(_clamp01(1.0 - rollout.predicted_clinging_after), 6),
            indirect_propagated_signal=round(propagated_signal, 6),
            latency_ok=action.latency_ms <= self.latency_budget_ms,
            safety_ok=rollout.predicted_intrusiveness < 0.85,
            is_synthetic=True,
        )


class AniccaWorld:
    """Single unified simulation environment hosting Entities, SocialGraph, Time & GameMaster."""

    def __init__(
        self,
        *,
        entities: Sequence[TwinEntity],
        game_master: GameMaster,
        hour_of_day: int = 12,
    ):
        self._entities: dict[str, TwinEntity] = {e.entity_id: e for e in entities}
        self._out_weights: dict[str, float] = {e.entity_id: 0.0 for e in entities}
        self.game_master = game_master
        self.hour_of_day = int(hour_of_day) % 24
        self.social_graph = SocialInfluenceGraph()
        for ent in entities:
            self.social_graph.add_node(ent.entity_id, prior_belief=ent.receptive_prior)
        self.trajectory_log: list[WorldStepOutcome] = []

    def get_entity(self, entity_id: str) -> TwinEntity:
        return self._entities[entity_id]

    def connect(self, src: str, dst: str, *, edge_type: str = "information", weight: float = 0.5) -> None:
        self.social_graph.add_edge(src, dst, edge_type=edge_type, weight=weight)
        self._out_weights[src] = self._out_weights.get(src, 0.0) + max(0.0, min(1.0, float(weight)))

    def select_social_referent(self) -> str:
        """Select highest-influence catalyst node (Paluck et al., PNAS 2016 Social Referents)."""
        if not self._out_weights:
            raise ValueError("AniccaWorld has no entities")
        return max(self._out_weights, key=lambda eid: self._out_weights[eid])

    def step(self, action: InterventionAction) -> WorldStepOutcome:
        seed_node = action.catalyst_id if action.catalyst_id is not None else action.target_id
        seed_strength = 0.0 if action.kind == "none" else 0.85
        propagated = self.social_graph.propagate(
            seed_adoption={seed_node: seed_strength},
            steps=1,
            info_gain=0.45,
            exposure_gain=0.20,
        )
        target_signal = propagated.get(action.target_id, 0.0)
        outcome = self.game_master.resolve(
            world=self,
            action=action,
            propagated_signal=target_signal,
        )
        self.trajectory_log.append(outcome)
        return outcome
