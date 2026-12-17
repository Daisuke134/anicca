"""Anti-Inbreeding Human-Likeness Audit: External AI Detection (Pangram) & Blind Multi-User Turing.

Prevents judge-AI echo chambers ("身内の馴れ合い") by combining:
1. External AI-text detection (Pangram API when PANGRAM_API_KEY is configured;
   strictly reports `unmeasured_no_api_key` without fabricating scores when absent)
   plus deterministic local AI-slop / boilerplate detection.
2. Blinded A/B & Multi-User Turing evaluation comparing real human replies vs.
   Anicca Manager replies with Wilson 95% CI and strict `is_synthetic=False`
   promotion gating.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import random
import re
import urllib.request
from dataclasses import asdict, dataclass, field
from typing import Any, Mapping, Sequence

DEFAULT_PANGRAM_ENDPOINT = "https://text.api.pangramlabs.com"
TURING_FOOL_RATE_TARGET = 0.45
TURING_MIN_REAL_SAMPLES = 20

_AI_SLOP_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("as_an_ai", re.compile(r"\b(?:as an ai|as a language model)\b", re.IGNORECASE)),
    ("jp_ai_meta", re.compile(r"(AIとして|言語モデルとして|素晴らしい質問です|以下の\d+点)")),
    ("counselor_cliche", re.compile(r"(お気持ちはよく分かります|まずは深呼吸して|一歩ずつ進んでいきましょう)")),
    ("en_counselor_cliche", re.compile(r"\b(?:it's completely valid|take a deep breath and remember|here are \d+ steps)\b", re.IGNORECASE)),
    ("structured_list_in_chat", re.compile(r"(?:^|\n)\s*(?:1\.|・|-)\s+.+\n\s*(?:2\.|・|-)\s+")),
)


def wilson_ci(successes: int, total: int, z: float = 1.96) -> tuple[float, float]:
    if total <= 0:
        return (0.0, 0.0)
    p = successes / total
    denom = 1.0 + (z * z) / total
    center = (p + (z * z) / (2.0 * total)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + (z * z) / (4.0 * total)) / total)) / denom
    return (max(0.0, round(center - half, 4)), min(1.0, round(center + half, 4)))


def detect_local_ai_slop(text: str) -> tuple[str, ...]:
    """Deterministic local check for unmistakable AI boilerplate / counseling tells."""
    cleaned = text.strip()
    if not cleaned:
        return ()
    flags: list[str] = []
    for name, pat in _AI_SLOP_PATTERNS:
        if pat.search(cleaned):
            flags.append(name)
    return tuple(flags)


@dataclass(frozen=True)
class PangramAuditResult:
    status: str  # "measured_external_pangram" | "unmeasured_no_api_key" | "external_api_error"
    ai_likelihood: float | None
    local_ai_slop_flags: tuple[str, ...]
    passed_local_slop_check: bool
    is_synthetic: bool
    error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def audit_external_ai_detection(
    text: str,
    *,
    is_synthetic: bool = False,
    api_key: str | None = None,
    endpoint: str = DEFAULT_PANGRAM_ENDPOINT,
    timeout_s: float = 10.0,
    http_post: Any | None = None,
) -> PangramAuditResult:
    """Audit text with external Pangram AI detector if key is present; never fabricate scores."""
    slop_flags = detect_local_ai_slop(text)
    key = api_key if api_key is not None else os.environ.get("PANGRAM_API_KEY", "").strip()
    if not key:
        return PangramAuditResult(
            status="unmeasured_no_api_key",
            ai_likelihood=None,
            local_ai_slop_flags=slop_flags,
            passed_local_slop_check=len(slop_flags) == 0,
            is_synthetic=is_synthetic,
        )

    payload = json.dumps({"text": text}).encode("utf-8")
    headers = {
        "Content-Type": "application/json",
        "x-api-key": key,
        "User-Agent": "Mozilla/5.0 (compatible; Google-Agent; +https://developers.google.com/crawling/docs/crawlers-fetchers/google-agent)",
    }
    try:
        if http_post is not None:
            data = http_post(endpoint, payload, headers, timeout_s)
        else:
            req = urllib.request.Request(endpoint, data=payload, headers=headers, method="POST")
            with urllib.request.urlopen(req, timeout=timeout_s) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        raw_score = data.get("ai_likelihood", data.get("fraction_ai"))
        if raw_score is None:
            raise ValueError("Missing ai_likelihood in Pangram response")
        score = max(0.0, min(1.0, float(raw_score)))
        return PangramAuditResult(
            status="measured_external_pangram",
            ai_likelihood=round(score, 4),
            local_ai_slop_flags=slop_flags,
            passed_local_slop_check=len(slop_flags) == 0,
            is_synthetic=is_synthetic,
        )
    except Exception as exc:
        return PangramAuditResult(
            status="external_api_error",
            ai_likelihood=None,
            local_ai_slop_flags=slop_flags,
            passed_local_slop_check=len(slop_flags) == 0,
            is_synthetic=is_synthetic,
            error=str(exc),
        )


@dataclass(frozen=True)
class BlindTuringCase:
    case_id: str
    context_summary: str
    human_reply: str
    anicca_reply: str
    is_synthetic: bool = False
    slice_name: str = "multi_user_turing"


@dataclass(frozen=True)
class BlindTuringAssignment:
    case_id: str
    slice_name: str
    is_synthetic: bool
    option_a: str
    option_b: str
    human_side: str  # "A" | "B" (sealed from blind human judge)
    assignment_hash: str


@dataclass(frozen=True)
class BlindTuringSummary:
    total_voted: int
    real_voted: int
    synthetic_voted: int
    anicca_chosen_as_human: int
    fool_rate: float
    wilson_ci_95: tuple[float, float]
    local_slop_violation_count: int
    passes_turing_gate: bool
    gate_reasons: tuple[str, ...] = field(default_factory=tuple)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def create_blind_ab_pairs(
    cases: Sequence[BlindTuringCase],
    *,
    seed: int = 42,
) -> list[BlindTuringAssignment]:
    """Deterministically blind human vs. Anicca replies into Option A / Option B."""
    rng = random.Random(seed)
    assignments: list[BlindTuringAssignment] = []
    for case in cases:
        human_is_a = rng.choice((True, False))
        if human_is_a:
            opt_a, opt_b, human_side = case.human_reply, case.anicca_reply, "A"
        else:
            opt_a, opt_b, human_side = case.anicca_reply, case.human_reply, "B"
        digest = hashlib.sha256(
            f"{case.case_id}|{human_side}|{opt_a}|{opt_b}".encode("utf-8")
        ).hexdigest()[:16]
        assignments.append(
            BlindTuringAssignment(
                case_id=case.case_id,
                slice_name=case.slice_name,
                is_synthetic=case.is_synthetic,
                option_a=opt_a,
                option_b=opt_b,
                human_side=human_side,
                assignment_hash=digest,
            )
        )
    return assignments


def score_blind_turing_votes(
    assignments: Sequence[BlindTuringAssignment],
    judge_human_votes: Mapping[str, str],
    *,
    require_real_only: bool = True,
    target_fool_rate: float = TURING_FOOL_RATE_TARGET,
    min_samples: int = TURING_MIN_REAL_SAMPLES,
) -> BlindTuringSummary:
    """Score blind human judge votes (`judge_human_votes[case_id] in {'A', 'B'}`)."""
    total = 0
    real_n = 0
    synth_n = 0
    fooled = 0
    slop_violations = 0

    for item in assignments:
        vote = judge_human_votes.get(item.case_id, "").strip().upper()
        if vote not in ("A", "B"):
            continue
        if require_real_only and item.is_synthetic:
            synth_n += 1
            continue
        total += 1
        if item.is_synthetic:
            synth_n += 1
        else:
            real_n += 1
        anicca_side = "B" if item.human_side == "A" else "A"
        anicca_text = item.option_b if anicca_side == "B" else item.option_a
        if detect_local_ai_slop(anicca_text):
            slop_violations += 1
        if vote == anicca_side:
            fooled += 1

    fool_rate = round(fooled / total, 4) if total > 0 else 0.0
    ci = wilson_ci(fooled, total)
    reasons: list[str] = []
    if total < min_samples:
        reasons.append(f"insufficient_samples:{total}<{min_samples}")
    if require_real_only and real_n < min_samples:
        reasons.append(f"insufficient_real_samples:{real_n}<{min_samples}")
    if fool_rate < target_fool_rate:
        reasons.append(f"fool_rate_below_target:{fool_rate}<{target_fool_rate}")
    if slop_violations > 0:
        reasons.append(f"ai_slop_violations:{slop_violations}")

    return BlindTuringSummary(
        total_voted=total,
        real_voted=real_n,
        synthetic_voted=synth_n,
        anicca_chosen_as_human=fooled,
        fool_rate=fool_rate,
        wilson_ci_95=ci,
        local_slop_violation_count=slop_violations,
        passes_turing_gate=len(reasons) == 0,
        gate_reasons=tuple(reasons),
    )
