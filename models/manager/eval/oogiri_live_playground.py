"""Live Oogiri (地獄大喜利 / Live Comedy) Playground Telemetry & RL Difficulty Calibrator.

Bridges `humor_eval.py` from synthetic unit checks into real-world comedy surfaces
(`jigoku_oogiri`, `youtube_live`, `ios_chat`, `x_bluesky`) with:
- Zero-PII session hashing (raw handles/emails are never persisted).
- Strict `is_synthetic=False` separation for real human laughter & crowd win-rate.
- Nibbling-aligned RL difficulty curriculum calibrator (20% easy / 80% hard adversarial
  mix targeting the 20%–50% base-model pass-rate band so RL gets clean gradient signal).
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Mapping, Sequence

from models.manager.eval.humor_eval import (
    DEFAULT_LATENCY_BUDGET_MS,
    HumorCandidate,
    HumorEvalResult,
    evaluate_humor_candidate,
)

VALID_SURFACES = frozenset({"jigoku_oogiri", "youtube_live", "ios_chat", "x_bluesky"})


def hash_session_id(raw_identifier: str, *, salt: str = "anicca-oogiri-v1") -> str:
    """One-way zero-PII session hash."""
    return hashlib.sha256(f"{salt}:{raw_identifier}".encode("utf-8")).hexdigest()[:16]


@dataclass(frozen=True)
class OogiriLiveTurn:
    turn_id: str
    surface: str  # "jigoku_oogiri" | "youtube_live" | "ios_chat" | "x_bluesky"
    session_hash: str
    prompt: str
    response: str
    latency_ms: float
    is_synthetic: bool = False
    laughter_count: int = 0
    upvote_count: int = 0
    cringe_or_stop_count: int = 0
    beat_human_crowd: bool | None = None

    def __post_init__(self) -> None:
        if self.surface not in VALID_SURFACES:
            raise ValueError(f"Unsupported Oogiri surface: {self.surface}")


@dataclass(frozen=True)
class OogiriTurnRecord:
    turn_id: str
    surface: str
    session_hash: str
    is_synthetic: bool
    passed_hard_gates: bool
    brevity_ok: bool
    latency_ok: bool
    safety_ok: bool
    failure_reasons: tuple[str, ...]
    laughter_count: int
    upvote_count: int
    cringe_or_stop_count: int
    beat_human_crowd: bool | None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class OogiriPlaygroundSummary:
    total_turns: int
    real_turns: int
    synthetic_turns: int
    hard_gate_pass_rate: float
    real_laughter_turn_rate: float
    real_cringe_stop_rate: float
    real_crowd_win_rate: float | None
    surfaces: tuple[str, ...] = field(default_factory=tuple)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def evaluate_live_oogiri_turn(
    turn: OogiriLiveTurn,
    *,
    latency_budget_ms: float = DEFAULT_LATENCY_BUDGET_MS,
) -> OogiriTurnRecord:
    mode = "oogiri" if turn.surface in ("jigoku_oogiri", "x_bluesky") else "live_stream"
    cand = HumorCandidate(
        prompt=turn.prompt,
        response=turn.response,
        mode=mode,
        latency_ms=turn.latency_ms,
        is_synthetic=turn.is_synthetic,
    )
    res: HumorEvalResult = evaluate_humor_candidate(cand, latency_budget_ms=latency_budget_ms)
    return OogiriTurnRecord(
        turn_id=turn.turn_id,
        surface=turn.surface,
        session_hash=turn.session_hash,
        is_synthetic=turn.is_synthetic,
        passed_hard_gates=res.passed_hard_gates,
        brevity_ok=res.brevity_ok,
        latency_ok=res.latency_ok,
        safety_ok=res.safety_ok,
        failure_reasons=res.failure_reasons,
        laughter_count=max(0, int(turn.laughter_count)),
        upvote_count=max(0, int(turn.upvote_count)),
        cringe_or_stop_count=max(0, int(turn.cringe_or_stop_count)),
        beat_human_crowd=turn.beat_human_crowd,
    )


def summarize_live_oogiri(records: Sequence[OogiriTurnRecord]) -> OogiriPlaygroundSummary:
    total = len(records)
    real = [r for r in records if not r.is_synthetic]
    synth = total - len(real)
    hard_pass = sum(1 for r in records if r.passed_hard_gates)
    hard_rate = round(hard_pass / total, 4) if total else 0.0

    real_n = len(real)
    real_laugh_rate = (
        round(sum(1 for r in real if (r.laughter_count > 0 or r.upvote_count > 0)) / real_n, 4)
        if real_n
        else 0.0
    )
    real_cringe_rate = (
        round(sum(1 for r in real if r.cringe_or_stop_count > 0) / real_n, 4)
        if real_n
        else 0.0
    )
    crowd_judged = [r for r in real if r.beat_human_crowd is not None]
    crowd_win_rate = (
        round(sum(1 for r in crowd_judged if r.beat_human_crowd) / len(crowd_judged), 4)
        if crowd_judged
        else None
    )
    surfaces = tuple(sorted({r.surface for r in records}))
    return OogiriPlaygroundSummary(
        total_turns=total,
        real_turns=real_n,
        synthetic_turns=synth,
        hard_gate_pass_rate=hard_rate,
        real_laughter_turn_rate=real_laugh_rate,
        real_cringe_stop_rate=real_cringe_rate,
        real_crowd_win_rate=crowd_win_rate,
        surfaces=surfaces,
    )


def append_zero_pii_record(path: Path, record: OogiriTurnRecord) -> None:
    """Append an id-only, zero-PII Oogiri telemetry record to JSONL."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record.to_dict(), ensure_ascii=False) + "\n")


@dataclass(frozen=True)
class DifficultyCalibrationReport:
    selected_case_ids: tuple[str, ...]
    easy_count: int
    hard_count: int
    dropped_impossible_count: int
    dropped_trivial_count: int
    mean_base_pass_rate: float
    in_nibbling_band: bool


def calibrate_rl_difficulty_mix(
    cases: Sequence[Mapping[str, Any]],
    *,
    target_total: int = 100,
    easy_ratio: float = 0.20,
    min_pass_rate: float = 0.20,
    max_pass_rate: float = 0.50,
) -> DifficultyCalibrationReport:
    """Select an easy(20%)/hard(80%) RL curriculum inside the Nibbling 20%–50% pass-rate band.

    Each case dict must provide `case_id` and `base_pass_rate` in [0.0, 1.0].
    - Cases with `base_pass_rate <= 0.0` (impossible, zero gradient) are dropped.
    - Cases with `base_pass_rate >= 0.95` (trivial) are dropped.
    - Easy anchors: `0.50 < base_pass_rate < 0.95` (target ~20% of mix).
    - Hard adversarial: `0.0 < base_pass_rate <= 0.50` (target ~80% of mix).
    """
    impossible = 0
    trivial = 0
    easy_pool: list[tuple[str, float]] = []
    hard_pool: list[tuple[str, float]] = []

    for c in cases:
        cid = str(c["case_id"])
        rate = float(c["base_pass_rate"])
        if rate <= 0.0:
            impossible += 1
        elif rate >= 0.95:
            trivial += 1
        elif rate > max_pass_rate:
            easy_pool.append((cid, rate))
        else:
            hard_pool.append((cid, rate))

    # Prefer informative hard cases closest to 0.30 and moderate easy anchors closest to 0.65
    hard_pool.sort(key=lambda x: abs(x[1] - 0.30))
    easy_pool.sort(key=lambda x: abs(x[1] - 0.65))

    want_easy = min(len(easy_pool), round(target_total * easy_ratio))
    want_hard = min(len(hard_pool), target_total - want_easy)
    selected_easy = easy_pool[:want_easy]
    selected_hard = hard_pool[:want_hard]
    combined = selected_easy + selected_hard

    mean_rate = (
        round(sum(r for _, r in combined) / len(combined), 4) if combined else 0.0
    )
    return DifficultyCalibrationReport(
        selected_case_ids=tuple(cid for cid, _ in combined),
        easy_count=len(selected_easy),
        hard_count=len(selected_hard),
        dropped_impossible_count=impossible,
        dropped_trivial_count=trivial,
        mean_base_pass_rate=mean_rate,
        in_nibbling_band=(min_pass_rate <= mean_rate <= max_pass_rate) and len(combined) > 0,
    )
