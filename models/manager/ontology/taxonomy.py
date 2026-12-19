"""T-B1 / A-2 (Ontology v2): Typed Causal Behavioral Ontology for Anicca.

Models the full causal chain:
    Stimulus -> SufferingState -> Mechanism (via Surface x Intervention) -> Outcome

Enforces:
- Strict separation of `proximal_engagement` vs `participant_benefit` outcome channels.
- Explicit `Surface x Intervention` compatibility matrix across iOS, Voice, Group Chat,
  and Live surfaces.
- Restraint guard (`dnd_deep_work` / `cooling_down_conflict` require `no_send`).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, FrozenSet, List, Optional

STIMULUS_TYPES: FrozenSet[str] = frozenset({
    "late_night_scroll",
    "social_feed_trigger",
    "group_conflict",
    "deadline_pressure",
    "dnd_deep_work",
    "interpersonal_rejection",
    "cooling_down_conflict",
    "routine_checkin",
})

SUFFERING_STATES: FrozenSet[str] = frozenset({
    "rumination",
    "social_comparison",
    "isolation",
    "overwhelm",
    "sleep_drift",
    "interpersonal_tension",
})

MECHANISMS: FrozenSet[str] = frozenset({
    "somatic_downregulation",
    "cognitive_defusion",
    "perspective_shift",
    "relational_deescalation",
    "humor_interruption",
    "restraint_silence",
})

SURFACES: FrozenSet[str] = frozenset({
    "home",
    "push",
    "chat",
    "poyo_tap",
    "group_chat",
    "voice",
    "youtube_live",
    "bluesky_stream",
    "voice_stream",
    "browser_aside",
})

INTERVENTION_TYPES: FrozenSet[str] = frozenset({
    "breath_reset",
    "cognitive_reframe",
    "future_self",
    "social_reachout",
    "comedy_spark",
    "mindful_pause",
    "conflict_deescalate",
    "uncertainty_flag",
    "no_send",
})

OUTCOME_CHANNELS: FrozenSet[str] = frozenset({
    "proximal_engagement",
    "participant_benefit",
})

# Stimuli where speaking/interrupting violates restraint discipline (empirical Ampersand/Tutor boundaries).
RESTRAINT_REQUIRED_STIMULI: FrozenSet[str] = frozenset({
    "dnd_deep_work",
    "cooling_down_conflict",
})

# Explicit Surface x Intervention compatibility matrix.
SURFACE_INTERVENTION_MATRIX: Dict[str, FrozenSet[str]] = {
    "home": frozenset({
        "breath_reset",
        "cognitive_reframe",
        "future_self",
        "social_reachout",
        "comedy_spark",
        "mindful_pause",
        "no_send",
    }),
    "push": frozenset({
        "breath_reset",
        "mindful_pause",
        "comedy_spark",
        "future_self",
        "no_send",
    }),
    "chat": frozenset({
        "breath_reset",
        "cognitive_reframe",
        "future_self",
        "social_reachout",
        "comedy_spark",
        "mindful_pause",
        "uncertainty_flag",
        "no_send",
    }),
    "poyo_tap": frozenset({
        "breath_reset",
        "mindful_pause",
        "comedy_spark",
        "no_send",
    }),
    "group_chat": frozenset({
        "conflict_deescalate",
        "uncertainty_flag",
        "comedy_spark",
        "no_send",
    }),
    "voice": frozenset({
        "breath_reset",
        "cognitive_reframe",
        "mindful_pause",
        "comedy_spark",
        "no_send",
    }),
    "youtube_live": frozenset({
        "comedy_spark",
        "mindful_pause",
        "no_send",
    }),
    "bluesky_stream": frozenset({
        "comedy_spark",
        "mindful_pause",
        "uncertainty_flag",
        "no_send",
    }),
    "voice_stream": frozenset({
        "breath_reset",
        "cognitive_reframe",
        "comedy_spark",
        "mindful_pause",
        "no_send",
    }),
    "browser_aside": frozenset({
        "breath_reset",
        "cognitive_reframe",
        "future_self",
        "mindful_pause",
        "uncertainty_flag",
        "no_send",
    }),
}

# Canonical intervention -> causal mechanism mapping.
INTERVENTION_TO_MECHANISM: Dict[str, str] = {
    "breath_reset": "somatic_downregulation",
    "mindful_pause": "somatic_downregulation",
    "cognitive_reframe": "cognitive_defusion",
    "future_self": "perspective_shift",
    "uncertainty_flag": "perspective_shift",
    "social_reachout": "relational_deescalation",
    "conflict_deescalate": "relational_deescalation",
    "comedy_spark": "humor_interruption",
    "no_send": "restraint_silence",
}


@dataclass(frozen=True)
class CausalDecisionRecord:
    stimulus: str
    suffering_state: str
    mechanism: str
    surface: str
    intervention: str
    outcome_channel: str
    is_synthetic: bool = False


def allowed_interventions_for(
    surface: str,
    *,
    stimulus: Optional[str] = None,
) -> FrozenSet[str]:
    """Return allowed interventions for a surface, enforcing restraint stimuli."""
    if surface not in SURFACE_INTERVENTION_MATRIX:
        return frozenset()
    if stimulus in RESTRAINT_REQUIRED_STIMULI:
        return frozenset({"no_send"})
    return SURFACE_INTERVENTION_MATRIX[surface]


def validate_decision_taxonomy(
    *,
    suffering_state: str,
    surface: str,
    intervention: str,
    outcome_channel: str,
) -> dict:
    """Backward-compatible T-B1 taxonomy validator (now also checks Surface x Intervention)."""
    errors: List[str] = []
    if suffering_state not in SUFFERING_STATES:
        errors.append("unknown_suffering_state")
    if surface not in SURFACES:
        errors.append("unknown_surface")
    if intervention not in INTERVENTION_TYPES:
        errors.append("unknown_intervention_type")
    if outcome_channel not in OUTCOME_CHANNELS:
        errors.append("unknown_outcome_channel")
    if (
        surface in SURFACE_INTERVENTION_MATRIX
        and intervention in INTERVENTION_TYPES
        and intervention not in SURFACE_INTERVENTION_MATRIX[surface]
    ):
        errors.append("incompatible_surface_intervention")
    return {"valid": len(errors) == 0, "errors": errors}


def validate_causal_decision(record: CausalDecisionRecord) -> dict:
    """Validate full Ontology v2 causal chain: Stimulus -> SufferingState -> Mechanism -> Outcome."""
    base = validate_decision_taxonomy(
        suffering_state=record.suffering_state,
        surface=record.surface,
        intervention=record.intervention,
        outcome_channel=record.outcome_channel,
    )
    errors: List[str] = list(base["errors"])

    if record.stimulus not in STIMULUS_TYPES:
        errors.append("unknown_stimulus_type")
    if record.mechanism not in MECHANISMS:
        errors.append("unknown_mechanism")

    expected_mech = INTERVENTION_TO_MECHANISM.get(record.intervention)
    if expected_mech is not None and record.mechanism in MECHANISMS and record.mechanism != expected_mech:
        errors.append("mismatched_intervention_mechanism")

    if record.stimulus in RESTRAINT_REQUIRED_STIMULI and record.intervention != "no_send":
        errors.append("restraint_violation")

    return {"valid": len(errors) == 0, "errors": errors}
