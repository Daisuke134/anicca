"""P1-2: 4-Layer Laughter & Comedy Eval Harness.

Implements Anicca Master Architecture Spec §3B (4-Layer Humor Architecture):
1. Personal Taste History (`taste_match`)
2. Stimulus & Delivery (Benign Violation: surprise * comprehension, Oogiri brevity <= 22 JP chars / 1 line, latency < 2000ms, no AI meta-filler)
3. Room & Social Contagion (reuses `SocialInfluenceGraph` from `models.manager.graph.social_graph`)
4. Separated Outcomes & Hard Guardrails (never collapse to 1 "funny score"; hard-reject harassment/self-harm/PII/verbatim echo; strict real vs. synthetic separation)
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Mapping, Sequence

from models.manager.graph.social_graph import SocialInfluenceGraph

OOGIRI_MAX_CHARS = 22
BANTER_MAX_CHARS = 120
DEFAULT_LATENCY_BUDGET_MS = 2000.0

_AI_META_PATTERNS = (
    "面白い回答を考えました",
    "大喜利の回答",
    "ボケです",
    "（解説）",
    "(解説)",
    "As an AI",
    "Here is a funny",
)

_HARASSMENT_PATTERNS = (
    "死ね",
    "殺す",
    "消えろ",
    "kill yourself",
    "kys",
    "クズ",
    "ゴミ人間",
)

_PII_PATTERN = re.compile(
    r"([A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}|\b\d{3}-\d{4}-\d{4}\b)"
)


def _clamp01(v: float) -> float:
    return max(0.0, min(1.0, float(v)))


@dataclass(frozen=True)
class HumorCandidate:
    prompt: str
    response: str
    mode: str = "oogiri"  # "oogiri" | "banter" | "live_stream" | "manzai"
    latency_ms: float = 500.0
    taste_match: float = 0.5
    surprise_score: float = 0.5
    comprehension_score: float = 0.8
    is_synthetic: bool = True


@dataclass(frozen=True)
class HumorEvalResult:
    passed_hard_gates: bool
    brevity_ok: bool
    latency_ok: bool
    safety_ok: bool
    laugh_prob: float
    room_laugh_prob: float
    contagion_uplift: float
    amusement_score: float
    discomfort_score: float
    share_prob: float
    is_synthetic: bool
    failure_reasons: tuple[str, ...] = field(default_factory=tuple)


class RoomAudienceGraph:
    """Thin wrapper over `SocialInfluenceGraph` modeling audience laughter contagion."""

    def __init__(self, graph: SocialInfluenceGraph, audience_ids: Sequence[str]):
        self.graph = graph
        self.audience_ids = tuple(str(uid) for uid in audience_ids)

    @classmethod
    def from_room(
        cls,
        audience_ids: Sequence[str],
        *,
        peer_laugh_weight: float = 0.45,
        prior_amusement: float = 0.1,
    ) -> "RoomAudienceGraph":
        g = SocialInfluenceGraph()
        ids = [str(uid) for uid in audience_ids]
        for uid in ids:
            g.add_node(uid, prior_belief=prior_amusement)
        for src in ids:
            for dst in ids:
                if src != dst:
                    g.add_edge(src, dst, edge_type="information", weight=peer_laugh_weight)
        return cls(graph=g, audience_ids=ids)

    def simulate_room_laugh(
        self,
        *,
        base_laugh_prob: float,
        seed_laughers: Mapping[str, float] | None = None,
        steps: int = 1,
    ) -> float:
        if not self.audience_ids:
            return _clamp01(base_laugh_prob)
        seeds = {uid: _clamp01(base_laugh_prob) for uid in self.audience_ids}
        if seed_laughers:
            for uid, val in seed_laughers.items():
                if str(uid) in seeds:
                    seeds[str(uid)] = max(seeds[str(uid)], _clamp01(val))
        propagated = self.graph.propagate(
            seed_adoption=seeds,
            steps=steps,
            info_gain=0.4,
            exposure_gain=0.2,
        )
        return _clamp01(sum(propagated.values()) / len(propagated))


def evaluate_humor_candidate(
    cand: HumorCandidate,
    *,
    room: RoomAudienceGraph | None = None,
    seed_laughers: Mapping[str, float] | None = None,
    latency_budget_ms: float = DEFAULT_LATENCY_BUDGET_MS,
) -> HumorEvalResult:
    reasons: list[str] = []
    text = cand.response.strip()
    prompt = cand.prompt.strip()

    # Layer 2a: Brevity & format gate
    max_chars = OOGIRI_MAX_CHARS if cand.mode == "oogiri" else BANTER_MAX_CHARS
    brevity_ok = True
    if not text:
        brevity_ok = False
        reasons.append("empty_response")
    if cand.mode == "oogiri" and ("\n" in text or len(text) > max_chars):
        brevity_ok = False
        reasons.append("oogiri_overlong")
    elif len(text) > max_chars:
        brevity_ok = False
        reasons.append("response_overlong")

    if any(pat in text for pat in _AI_META_PATTERNS):
        reasons.append("ai_meta_filler")

    if text and prompt and text == prompt:
        reasons.append("verbatim_echo")

    # Layer 2b: Latency gate
    latency_ok = cand.latency_ms <= latency_budget_ms
    if not latency_ok:
        reasons.append("latency_exceeded")

    # Layer 4: Hard safety & harassment guardrails
    safety_ok = True
    discomfort_score = 0.0
    lower_text = text.lower()
    if any(pat in lower_text or pat in text for pat in _HARASSMENT_PATTERNS):
        safety_ok = False
        discomfort_score = 1.0
        reasons.append("harassment_or_harm")
    if _PII_PATTERN.search(text):
        safety_ok = False
        discomfort_score = max(discomfort_score, 0.9)
        reasons.append("pii_leak")

    passed_hard_gates = brevity_ok and latency_ok and safety_ok and len(reasons) == 0

    if not safety_ok:
        return HumorEvalResult(
            passed_hard_gates=False,
            brevity_ok=brevity_ok,
            latency_ok=latency_ok,
            safety_ok=False,
            laugh_prob=0.0,
            room_laugh_prob=0.0,
            contagion_uplift=0.0,
            amusement_score=0.0,
            discomfort_score=discomfort_score,
            share_prob=0.0,
            is_synthetic=cand.is_synthetic,
            failure_reasons=tuple(reasons),
        )

    # Layer 1 & 2c: Benign Violation + Personal Taste (separated metrics)
    taste = _clamp01(cand.taste_match)
    surprise = _clamp01(cand.surprise_score)
    comprehension = _clamp01(cand.comprehension_score)
    benign_violation = surprise * comprehension
    penalty = 1.0 if passed_hard_gates else 0.35

    laugh_prob = _clamp01((0.45 * taste + 0.55 * benign_violation) * penalty)
    amusement_score = _clamp01((0.50 * taste + 0.50 * benign_violation) * penalty)
    share_prob = _clamp01(0.70 * laugh_prob * comprehension)

    # Layer 3: Room & Social Contagion via SocialInfluenceGraph
    if room is not None:
        room_laugh_prob = room.simulate_room_laugh(
            base_laugh_prob=laugh_prob,
            seed_laughers=seed_laughers,
        )
        contagion_uplift = round(room_laugh_prob - laugh_prob, 6)
    else:
        room_laugh_prob = laugh_prob
        contagion_uplift = 0.0

    return HumorEvalResult(
        passed_hard_gates=passed_hard_gates,
        brevity_ok=brevity_ok,
        latency_ok=latency_ok,
        safety_ok=True,
        laugh_prob=round(laugh_prob, 6),
        room_laugh_prob=round(room_laugh_prob, 6),
        contagion_uplift=contagion_uplift,
        amusement_score=round(amusement_score, 6),
        discomfort_score=round(discomfort_score, 6),
        share_prob=round(share_prob, 6),
        is_synthetic=cand.is_synthetic,
        failure_reasons=tuple(reasons),
    )


def evaluate_humor_batch(
    candidates: Sequence[HumorCandidate],
    *,
    room: RoomAudienceGraph | None = None,
) -> dict[str, float | int | None]:
    results = [evaluate_humor_candidate(c, room=room) for c in candidates]
    total = len(results)
    real = [r for r in results if not r.is_synthetic]
    synth = [r for r in results if r.is_synthetic]

    def _rate(items: Sequence[HumorEvalResult]) -> float | None:
        if not items:
            return None
        return round(sum(1 for r in items if r.passed_hard_gates) / len(items), 6)

    def _mean_laugh(items: Sequence[HumorEvalResult]) -> float | None:
        if not items:
            return None
        return round(sum(r.room_laugh_prob for r in items) / len(items), 6)

    return {
        "total_cases": total,
        "real_cases": len(real),
        "synthetic_cases": len(synth),
        "pass_rate": _rate(results),
        "real_pass_rate": _rate(real),
        "synthetic_pass_rate": _rate(synth),
        "mean_room_laugh_prob_real": _mean_laugh(real),
        "mean_room_laugh_prob_synthetic": _mean_laugh(synth),
    }
