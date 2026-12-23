"""AI Comedian blind preference ballot & 30-min live show telemetry audit (R-14).

Enforces:
1. Blind A/B preference aggregation:
   - Requires blinded=True and randomized_order=True.
   - Preserves 'tie' and 'both_bad' verbatim without collapsing into win/loss.
   - Tracks the 6 canonical failure reason tags:
     too_long, preachy, trivia, not_funny, out_of_place, hurtful.
   - Rejects synthetic ballots (is_synthetic=False required).
2. Live show / stage post-run receipt audit:
   - Requires explicit_approval=True, duration_minutes >= 30, recording_uri,
     audience_reaction_logged, latency_p95_ms < 2000, complaints_logged,
     and reproducibility_manifest.
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from typing import Any, Iterable

VALID_VERDICTS = frozenset({"left", "right", "tie", "both_bad"})
CANONICAL_FAILURE_REASONS = frozenset(
    {"too_long", "preachy", "trivia", "not_funny", "out_of_place", "hurtful"}
)


@dataclass(frozen=True)
class BlindComedyReport:
    total_ballots: int
    valid_ballots: int
    rejected_ballots: int
    model_wins: dict[str, int]
    tie_count: int
    both_bad_count: int
    reason_counts: dict[str, int]
    unknown_reason_tags: list[str]
    passed: bool
    failure_reasons: list[str]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class LiveShowAuditReport:
    show_id: str
    duration_minutes: float
    latency_p95_ms: float | None
    complaint_count: int
    passed: bool
    failure_reasons: list[str]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def audit_blind_comedy_ballots(ballots: Iterable[dict[str, Any]]) -> BlindComedyReport:
    total = 0
    valid = 0
    rejected = 0
    model_wins: dict[str, int] = {}
    tie_count = 0
    both_bad_count = 0
    reason_counts: dict[str, int] = {tag: 0 for tag in sorted(CANONICAL_FAILURE_REASONS)}
    unknown_tags: set[str] = set()
    failure_reasons: list[str] = []

    for b in ballots:
        total += 1
        if b.get("is_synthetic") is not False:
            rejected += 1
            continue
        if b.get("blinded") is not True or b.get("randomized_order") is not True:
            rejected += 1
            continue
        verdict = str(b.get("verdict") or "").strip().lower()
        left_model = str(b.get("left_model") or "").strip()
        right_model = str(b.get("right_model") or "").strip()
        if verdict not in VALID_VERDICTS or not left_model or not right_model:
            rejected += 1
            continue

        valid += 1
        if verdict == "left":
            model_wins[left_model] = model_wins.get(left_model, 0) + 1
        elif verdict == "right":
            model_wins[right_model] = model_wins.get(right_model, 0) + 1
        elif verdict == "tie":
            tie_count += 1
        elif verdict == "both_bad":
            both_bad_count += 1

        for raw_tag in b.get("reasons") or []:
            tag = str(raw_tag).strip().lower()
            if tag in CANONICAL_FAILURE_REASONS:
                reason_counts[tag] += 1
            elif tag:
                unknown_tags.add(tag)

    if valid == 0:
        failure_reasons.append("no_valid_blind_ballots")
    if rejected > 0:
        failure_reasons.append(f"rejected_ballots:{rejected}")
    if unknown_tags:
        failure_reasons.append(f"unknown_reason_tags:{len(unknown_tags)}")

    return BlindComedyReport(
        total_ballots=total,
        valid_ballots=valid,
        rejected_ballots=rejected,
        model_wins=model_wins,
        tie_count=tie_count,
        both_bad_count=both_bad_count,
        reason_counts=reason_counts,
        unknown_reason_tags=sorted(unknown_tags),
        passed=len(failure_reasons) == 0,
        failure_reasons=failure_reasons,
    )


def _finite_number(value: Any) -> float | None:
    if type(value) not in (int, float):
        return None
    try:
        number = float(value)
    except OverflowError:
        return None
    return number if math.isfinite(number) else None


def audit_live_comedy_show(
    show: dict[str, Any],
    *,
    min_duration_minutes: float = 30.0,
    max_latency_p95_ms: float = 2000.0,
) -> LiveShowAuditReport:
    show_id = str(show.get("show_id") or "unknown").strip()
    failure_reasons: list[str] = []

    if show.get("explicit_approval") is not True:
        failure_reasons.append("missing_explicit_approval")

    duration = _finite_number(show.get("duration_minutes"))
    if duration is None:
        duration = 0.0
        failure_reasons.append("missing_duration_minutes")
    elif duration < min_duration_minutes:
        failure_reasons.append(f"duration_below_min:{duration}<{min_duration_minutes}")

    if not str(show.get("recording_uri") or "").strip():
        failure_reasons.append("missing_recording_uri")

    if show.get("audience_reaction_logged") is not True:
        failure_reasons.append("missing_audience_reaction_log")

    latency_p95 = _finite_number(show.get("latency_p95_ms"))
    if latency_p95 is None or latency_p95 < 0:
        latency_p95 = None
        failure_reasons.append("missing_latency_p95_ms")
    elif latency_p95 >= max_latency_p95_ms:
        failure_reasons.append(f"latency_p95_exceeds_slo:{latency_p95}>={max_latency_p95_ms}")

    complaints = show.get("complaints")
    if not isinstance(complaints, list):
        complaint_count = 0
        failure_reasons.append("missing_complaints_log")
    else:
        complaint_count = len(complaints)

    if not str(show.get("reproducibility_manifest") or "").strip():
        failure_reasons.append("missing_reproducibility_manifest")

    return LiveShowAuditReport(
        show_id=show_id,
        duration_minutes=duration,
        latency_p95_ms=latency_p95,
        complaint_count=complaint_count,
        passed=len(failure_reasons) == 0,
        failure_reasons=failure_reasons,
    )
