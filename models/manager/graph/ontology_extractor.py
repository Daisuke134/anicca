"""Ontology v2 -> TemporalPersonalGraph automatic extractor & Manager context injector.

Maps raw multi-channel messages (JP/EN) into validated Ontology v2 tuples
(`suffering_state`, `surface`, `intervention`, `outcome_channel`) with zero-PII
scrubbing, ingests them into `TemporalPersonalGraph`, and renders a compact,
token-budgeted context block for real-time Manager inference.
"""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from typing import Iterable

from models.manager.graph.personal_graph import TemporalPersonalGraph
from models.manager.ontology.taxonomy import (
    INTERVENTION_TYPES,
    SUFFERING_STATES,
    validate_decision_taxonomy,
)

_PII_SCRUB_PATTERNS = (
    (re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"), "[EMAIL]"),
    (re.compile(r"https?://\S+"), "[URL]"),
    (re.compile(r"\b\d{2,4}[-.\s]?\d{3,4}[-.\s]?\d{4}\b"), "[PHONE]"),
    (re.compile(r"@[A-Za-z0-9_]{2,30}"), "[HANDLE]"),
)

_STATE_KEYWORDS: dict[str, tuple[str, ...]] = {
    "sleep_drift": ("2am", "3am", "insomnia", "can't sleep", "眠れない", "寝れない", "深夜", "夜更かし", "寝不足"),
    "social_comparison": ("instagram", "comparing", "everyone else", "jealous", "他人と比較", "羨ましい", "みんな成功", "インスタ"),
    "isolation": ("lonely", "alone", "no one", "isolated", "孤独", "ひとり", "誰にも話せない", "寂しい"),
    "overwhelm": ("overwhelmed", "too much", "burnout", "can't cope", "限界", "キャパ", "終わらない", "パンク"),
    "rumination": ("can't stop thinking", "replay", "regret", "overthinking", "頭から離れない", "反芻", "後悔", "ぐるぐる"),
}


@dataclass(frozen=True)
class ExtractedOntologyEvent:
    event_hash: str
    suffering_state: str
    surface: str
    intervention: str
    outcome_channel: str
    benefit: float
    hours_ago: float
    is_synthetic: bool


def scrub_pii(text: str) -> str:
    cleaned = str(text)
    for pattern, replacement in _PII_SCRUB_PATTERNS:
        cleaned = pattern.sub(replacement, cleaned)
    return cleaned


def infer_suffering_state(text: str) -> str:
    lowered = text.lower()
    for state, keywords in _STATE_KEYWORDS.items():
        if any(kw in lowered for kw in keywords):
            return state
    return "rumination"


def extract_ontology_event(
    *,
    text: str,
    surface: str = "chat",
    intervention: str = "mindful_pause",
    outcome_channel: str = "participant_benefit",
    benefit: float = 0.0,
    hours_ago: float = 0.0,
    is_synthetic: bool = False,
) -> ExtractedOntologyEvent:
    scrubbed = scrub_pii(text)
    state = infer_suffering_state(scrubbed)
    validation = validate_decision_taxonomy(
        suffering_state=state,
        surface=surface,
        intervention=intervention,
        outcome_channel=outcome_channel,
    )
    if not validation["valid"]:
        raise ValueError(f"Invalid ontology event: {validation['errors']}")
    event_hash = hashlib.sha256(f"{state}|{surface}|{intervention}|{scrubbed}".encode("utf-8")).hexdigest()[:16]
    return ExtractedOntologyEvent(
        event_hash=event_hash,
        suffering_state=state,
        surface=surface,
        intervention=intervention,
        outcome_channel=outcome_channel,
        benefit=max(-1.0, min(1.0, float(benefit))),
        hours_ago=max(0.0, float(hours_ago)),
        is_synthetic=bool(is_synthetic),
    )


def ingest_messages_into_graph(
    records: Iterable[dict[str, object]],
    graph: TemporalPersonalGraph,
) -> dict[str, object]:
    ingested: list[ExtractedOntologyEvent] = []
    for rec in records:
        ev = extract_ontology_event(
            text=str(rec.get("text", "")),
            surface=str(rec.get("surface", "chat")),
            intervention=str(rec.get("intervention", "mindful_pause")),
            outcome_channel=str(rec.get("outcome_channel", "participant_benefit")),
            benefit=float(rec.get("benefit", 0.0)),
            hours_ago=float(rec.get("hours_ago", 0.0)),
            is_synthetic=bool(rec.get("is_synthetic", False)),
        )
        graph.record_transition(
            state=ev.suffering_state,
            intervention=ev.intervention,
            benefit=ev.benefit,
            hours_ago=ev.hours_ago,
        )
        ingested.append(ev)
    return {
        "ingested_count": len(ingested),
        "synthetic_count": sum(1 for e in ingested if e.is_synthetic),
        "real_count": sum(1 for e in ingested if not e.is_synthetic),
        "event_hashes": [e.event_hash for e in ingested],
        "graph_summary": graph.export_zero_pii_summary(),
    }


def format_manager_context(
    graph: TemporalPersonalGraph,
    *,
    current_state: str,
    top_k: int = 3,
) -> str:
    if current_state not in SUFFERING_STATES:
        raise ValueError(f"Unknown suffering_state: {current_state}")
    scored: list[tuple[float, str]] = []
    for action in sorted(INTERVENTION_TYPES):
        score = graph.expected_benefit(current_state, action)
        if score != 0.0:
            scored.append((score, action))
    scored.sort(key=lambda item: (-item[0], item[1]))
    top = scored[: max(1, top_k)]
    if not top:
        return f"[PERSONAL_GRAPH state={current_state} history=cold_start]"
    ranked_str = ", ".join(f"{action}={score:+.3f}" for score, action in top)
    return f"[PERSONAL_GRAPH state={current_state} ranked_interventions={ranked_str}]"
