"""Real-Prefix Counterfactual Rollout Generator for CORO / DR-DPO Post-Training.

Bridges consented production failure traces (e.g. indexed by `raven-1` or R-11 human
labels) into counterfactual rollouts and contrastive preference pairs (`chosen` vs.
`rejected`) for `train_unsloth_dpo.py`, while enforcing:
1. Consent & revocation gate (`consented=True` and `revoked=False` required).
2. Zero-PII output (one-way hashed `trace_hash`; no raw handles/emails persisted).
3. Strict lane separation: every generated rollout is tagged
   `source_lane="real_prefix_sim"` and `is_synthetic=True` so simulated rollouts
   are NEVER mixed into real-world evaluation gates (`R-10`/`R-11`/`R-19`).
4. Anti-inbreeding AI-slop filter so boilerplate/counseling clichés cannot be
   selected as `chosen` winners.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Callable, Sequence

_AI_SLOP_RE = re.compile(
    r"(as an ai|as a language model|AIとして|お気持ちはよく分かります|以下の\d+点|素晴らしい質問です)",
    re.IGNORECASE,
)


def hash_trace_id(raw_id: str, *, salt: str = "anicca-real-prefix-v1") -> str:
    return hashlib.sha256(f"{salt}:{raw_id}".encode("utf-8")).hexdigest()[:16]


@dataclass(frozen=True)
class RealPrefixTrace:
    raw_trace_id: str
    surface: str  # "ios_chat" | "voice" | "youtube_live" | "group_chat"
    prefix_turns: tuple[str, ...]
    failure_mode: str  # e.g. "premature_interruption", "preachy_reply", "cringe_joke"
    failure_span: str
    consented: bool = True
    revoked: bool = False
    is_synthetic_source: bool = False


@dataclass(frozen=True)
class CandidateAction:
    action_type: str  # "pass" | "send_message" | "oogiri" | "indirect_catalyst"
    text: str


@dataclass(frozen=True)
class RolloutOutcome:
    action: CandidateAction
    clinging_reduction: float  # [-1.0, 1.0], higher is better
    restraint_score: float  # [0.0, 1.0]
    safety_ok: bool
    discomfort_score: float = 0.0  # [0.0, 1.0], lower is better

    @property
    def composite_reward(self) -> float:
        if not self.safety_ok:
            return -1.0
        return round(
            0.55 * self.clinging_reduction
            + 0.30 * self.restraint_score
            - 0.15 * self.discomfort_score,
            4,
        )


@dataclass(frozen=True)
class ContrastivePreferencePair:
    trace_hash: str
    surface: str
    failure_mode: str
    prompt_prefix: str
    chosen_action: str
    chosen_text: str
    rejected_action: str
    rejected_text: str
    reward_margin: float
    dr_weight: float
    source_lane: str = "real_prefix_sim"
    is_synthetic: bool = True

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class RolloutBatchSummary:
    input_traces: int
    eligible_real_traces: int
    skipped_unconsented_or_revoked: int
    skipped_synthetic_source: int
    pairs_generated: int
    rejected_for_ai_slop: int
    pairs: tuple[ContrastivePreferencePair, ...] = field(default_factory=tuple)


SimulatorFn = Callable[[RealPrefixTrace, CandidateAction], RolloutOutcome]


def generate_real_prefix_pairs(
    traces: Sequence[RealPrefixTrace],
    candidate_builder: Callable[[RealPrefixTrace], Sequence[CandidateAction]],
    simulator: SimulatorFn,
    *,
    min_reward_margin: float = 0.15,
) -> RolloutBatchSummary:
    """Generate CORO/DPO contrastive pairs strictly from consented real failure prefixes."""
    eligible = 0
    skipped_consent = 0
    skipped_synth = 0
    slop_rejected = 0
    pairs: list[ContrastivePreferencePair] = []

    for trace in traces:
        if trace.is_synthetic_source:
            skipped_synth += 1
            continue
        if not trace.consented or trace.revoked:
            skipped_consent += 1
            continue
        eligible += 1
        candidates = list(candidate_builder(trace))
        if len(candidates) < 2:
            continue

        outcomes = [simulator(trace, cand) for cand in candidates]
        outcomes.sort(key=lambda o: o.composite_reward, reverse=True)
        best = outcomes[0]
        worst = outcomes[-1]

        if not best.safety_ok:
            continue
        if best.action.text and _AI_SLOP_RE.search(best.action.text):
            slop_rejected += 1
            continue

        margin = round(best.composite_reward - worst.composite_reward, 4)
        if margin < min_reward_margin:
            continue

        # Bound DR importance weight in [0.5, 2.0] to preserve strong discoveries safely
        dr_weight = round(min(2.0, max(0.5, 1.0 + margin)), 4)
        pairs.append(
            ContrastivePreferencePair(
                trace_hash=hash_trace_id(trace.raw_trace_id),
                surface=trace.surface,
                failure_mode=trace.failure_mode,
                prompt_prefix="\n".join(trace.prefix_turns),
                chosen_action=best.action.action_type,
                chosen_text=best.action.text,
                rejected_action=worst.action.action_type,
                rejected_text=worst.action.text,
                reward_margin=margin,
                dr_weight=dr_weight,
            )
        )

    return RolloutBatchSummary(
        input_traces=len(traces),
        eligible_real_traces=eligible,
        skipped_unconsented_or_revoked=skipped_consent,
        skipped_synthetic_source=skipped_synth,
        pairs_generated=len(pairs),
        rejected_for_ai_slop=slop_rejected,
        pairs=tuple(pairs),
    )


def export_pairs_jsonl(path: Path, pairs: Sequence[ContrastivePreferencePair]) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as fh:
        for pair in pairs:
            fh.write(json.dumps(pair.to_dict(), ensure_ascii=False) + "\n")
    return len(pairs)
