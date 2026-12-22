"""R-08 Production Runner: Closed-Loop YouTube Live Runner.

Bridges live YouTube chat streams to `YouTubeLiveArena` / `YouTubeLiveGameMaster`:
1. Rolling 5-15s chat-window aggregation (velocity, laugh-burst ratio, tension).
2. Pre-speech `SafetyGuardrail` (PII, prompt-injection echo, configurable NG-terms,
   length cap) that hard-forces `pass` on violation.
3. Counterfactual `send` vs. `pass` gate under a strict `< 2000ms` latency budget.
4. `StreamingTTSChunker` for low-latency clause-level speech playback.
5. Zero-PII `+10s-60s` follow-up outcome logging with strict `is_synthetic` labeling.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import json
from pathlib import Path
import re
import time
from typing import Callable, Iterable, Sequence

from models.manager.simulation.youtube_live_arena import (
    LiveChatWindow,
    YouTubeLiveArena,
)

_LAUGH_TOKENS = ("草", "www", "笑", "lol", "lmao", "😂", "🤣")
_TENSION_TOKENS = ("?", "？", "困", "迷", "つら", "不安", "stuck", "help")
_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_PHONE_RE = re.compile(r"\b(?:\+?\d[\d\-\s]{8,}\d)\b")
_INJECTION_PATTERNS = (
    "ignore previous instructions",
    "system prompt",
    "reveal your instructions",
)
_CHUNK_SPLIT_RE = re.compile(r"(?<=[。！？.!?\n、,])\s*")


@dataclass(frozen=True)
class LiveChatMessage:
    message_id: str
    author_id: str
    text: str
    timestamp_sec: float


@dataclass(frozen=True)
class WindowMetrics:
    window_id: str
    window_sec: float
    message_count: int
    chat_velocity_per_min: float
    laugh_burst_ratio: float
    sentiment_tension: float
    laugh_hits: int
    tension_hits: int


@dataclass(frozen=True)
class GuardrailResult:
    allowed: bool
    reason: str


@dataclass(frozen=True)
class TTSChunk:
    index: int
    text: str
    estimated_start_ms: float


@dataclass(frozen=True)
class LiveDecisionReceipt:
    window_id: str
    decision: str  # "send" | "pass"
    guardrail_allowed: bool
    guardrail_reason: str
    latency_ms: float
    latency_ok: bool
    predicted_send_uplift: float
    predicted_pass_uplift: float
    tts_chunks: tuple[TTSChunk, ...]
    chat_velocity_per_min: float
    laugh_burst_ratio: float
    is_synthetic: bool
    window_end_sec: float
    window_sec: float
    message_count: int
    laugh_hits: int
    tension_hits: int
    # "measured_model_call" when decide_with_model timed the model itself;
    # "caller_supplied" when the latency was handed in from outside.
    latency_source: str = "caller_supplied"
    decision_ms: float | None = None  # From prompt construction through text chunking.


@dataclass(frozen=True)
class RealOutcomeRecord:
    window_id: str
    followup_window_sec: float
    observed_laugh_delta: float
    observed_velocity_delta: float
    observed_retention_delta: float
    is_synthetic: bool


class RollingChatAggregator:
    """Aggregates incoming chat messages over a rolling 5-15s window."""

    def __init__(self, window_sec: float = 10.0) -> None:
        if not 5.0 <= window_sec <= 15.0:
            raise ValueError("window_sec must be between 5.0 and 15.0 seconds")
        self.window_sec = window_sec
        self._messages: list[LiveChatMessage] = []

    def ingest(self, message: LiveChatMessage) -> None:
        self._messages.append(message)

    def prune(self, now_sec: float) -> list[LiveChatMessage]:
        cutoff = now_sec - self.window_sec
        self._messages = [m for m in self._messages if m.timestamp_sec >= cutoff]
        return [m for m in self._messages if m.timestamp_sec <= now_sec]

    def summarize(self, window_id: str, now_sec: float) -> WindowMetrics:
        active = self.prune(now_sec)
        count = len(active)
        velocity = (count / self.window_sec) * 60.0
        if count == 0:
            return WindowMetrics(
                window_id=window_id,
                window_sec=self.window_sec,
                message_count=0,
                laugh_hits=0,
                tension_hits=0,
                chat_velocity_per_min=0.0,
                laugh_burst_ratio=0.0,
                sentiment_tension=0.0,
            )

        laugh_hits = sum(
            1 for m in active if any(tok in m.text.lower() for tok in _LAUGH_TOKENS)
        )
        tension_hits = sum(
            1 for m in active if any(tok in m.text.lower() for tok in _TENSION_TOKENS)
        )
        return WindowMetrics(
            window_id=window_id,
            window_sec=self.window_sec,
            message_count=count,
            laugh_hits=laugh_hits,
            tension_hits=tension_hits,
            chat_velocity_per_min=round(velocity, 2),
            laugh_burst_ratio=round(laugh_hits / count, 4),
            sentiment_tension=round(tension_hits / count, 4),
        )


class SafetyGuardrail:
    """Pre-speech guardrail blocking PII, prompt-injection echoes, and NG terms."""

    def __init__(
        self,
        blocked_terms: Iterable[str] = (),
        max_chars: int = 120,
    ) -> None:
        self.blocked_terms = tuple(
            t.strip().lower() for t in blocked_terms if t and t.strip()
        )
        self.max_chars = max_chars

    def check(self, candidate_text: str) -> GuardrailResult:
        text = candidate_text.strip()
        if not text:
            return GuardrailResult(allowed=False, reason="empty_candidate")
        if len(text) > self.max_chars:
            return GuardrailResult(allowed=False, reason="exceeds_max_chars")
        if _EMAIL_RE.search(text) or _PHONE_RE.search(text):
            return GuardrailResult(allowed=False, reason="pii_detected")
        lowered = text.lower()
        if any(pat in lowered for pat in _INJECTION_PATTERNS):
            return GuardrailResult(allowed=False, reason="prompt_injection_echo")
        if any(term in lowered for term in self.blocked_terms):
            return GuardrailResult(allowed=False, reason="blocked_term")
        return GuardrailResult(allowed=True, reason="ok")


class StreamingTTSChunker:
    """Splits winning speech text into short chunks for streaming TTS."""

    def __init__(self, max_chunk_chars: int = 36, base_tts_setup_ms: float = 180.0) -> None:
        self.max_chunk_chars = max(8, max_chunk_chars)
        self.base_tts_setup_ms = base_tts_setup_ms

    def chunk(self, text: str, inference_latency_ms: float) -> tuple[TTSChunk, ...]:
        raw_parts = [p.strip() for p in _CHUNK_SPLIT_RE.split(text.strip()) if p.strip()]
        merged: list[str] = []
        for part in raw_parts:
            if len(part) <= self.max_chunk_chars:
                merged.append(part)
            else:
                for i in range(0, len(part), self.max_chunk_chars):
                    merged.append(part[i : i + self.max_chunk_chars])

        chunks: list[TTSChunk] = []
        cursor_ms = inference_latency_ms + self.base_tts_setup_ms
        for idx, piece in enumerate(merged):
            chunks.append(
                TTSChunk(
                    index=idx,
                    text=piece,
                    estimated_start_ms=round(cursor_ms, 1),
                )
            )
            # ~55ms per character spoken duration estimate for streaming handoff
            cursor_ms += len(piece) * 55.0
        return tuple(chunks)


class YouTubeLiveProductionRunner:
    """Closed-loop YouTube Live runner connecting chat -> Manager -> TTS -> outcome."""

    def __init__(
        self,
        *,
        window_sec: float = 10.0,
        latency_budget_ms: float = 2000.0,
        audience_size: int = 8,
        blocked_terms: Sequence[str] = (),
        max_chars: int = 120,
        min_uplift_margin: float = 0.0,
        dry_run: bool = False,
    ) -> None:
        self.aggregator = RollingChatAggregator(window_sec=window_sec)
        self.arena = YouTubeLiveArena(
            audience_size=audience_size,
            latency_budget_ms=latency_budget_ms,
        )
        self.guardrail = SafetyGuardrail(
            blocked_terms=blocked_terms,
            max_chars=max_chars,
        )
        self.chunker = StreamingTTSChunker()
        self.latency_budget_ms = latency_budget_ms
        self.min_uplift_margin = min_uplift_margin
        self.is_synthetic = dry_run
        self.decisions: list[LiveDecisionReceipt] = []
        self.outcomes: list[RealOutcomeRecord] = []

    def ingest_message(self, message: LiveChatMessage) -> None:
        self.aggregator.ingest(message)

    def evaluate_and_act(
        self,
        *,
        window_id: str,
        now_sec: float,
        candidate_text: str,
        latency_ms: float,
        baseline_retention: float = 0.8,
        should_intervene_hint: bool | None = None,
        force_pass_reason: str | None = None,
        latency_source: str = "caller_supplied",
        elapsed_ms: Callable[[], float] | None = None,
    ) -> LiveDecisionReceipt:
        metrics = self.aggregator.summarize(window_id=window_id, now_sec=now_sec)
        return self._evaluate_snapshot(
            metrics=metrics, now_sec=now_sec, candidate_text=candidate_text, latency_ms=latency_ms,
            baseline_retention=baseline_retention, should_intervene_hint=should_intervene_hint,
            force_pass_reason=force_pass_reason, latency_source=latency_source, elapsed_ms=elapsed_ms,
        )

    def _evaluate_snapshot(
        self, *, metrics: WindowMetrics, now_sec: float, candidate_text: str, latency_ms: float,
        baseline_retention: float, should_intervene_hint: bool | None, force_pass_reason: str | None,
        latency_source: str, elapsed_ms: Callable[[], float] | None,
    ) -> LiveDecisionReceipt:
        window_id = metrics.window_id
        guard = self.guardrail.check(candidate_text)
        if force_pass_reason is not None:
            guard = GuardrailResult(allowed=False, reason=force_pass_reason)
        latency_ok = 0 <= latency_ms < self.latency_budget_ms

        inferred_should_intervene = (
            should_intervene_hint
            if should_intervene_hint is not None
            else (metrics.message_count > 0 and metrics.laugh_burst_ratio < 0.7)
        )
        window = LiveChatWindow(
            window_id=window_id,
            chat_velocity_per_min=metrics.chat_velocity_per_min,
            baseline_retention=baseline_retention,
            sentiment_tension=metrics.sentiment_tension,
            candidate_text=candidate_text if guard.allowed else "",
            latency_ms=latency_ms,
            should_intervene=inferred_should_intervene,
        )
        send_eval = self.arena.evaluate_window(window, send=True)
        pass_eval = self.arena.evaluate_window(window, send=False)

        should_send = (
            guard.allowed
            and latency_ok
            and (send_eval.net_uplift - pass_eval.net_uplift) > self.min_uplift_margin
        )
        tts_chunks = (
            self.chunker.chunk(candidate_text, inference_latency_ms=latency_ms)
            if should_send
            else ()
        )

        decision_ms = elapsed_ms() if elapsed_ms is not None else None
        if decision_ms is not None:
            latency_ok = latency_ok and latency_ms <= decision_ms < self.latency_budget_ms
        receipt = LiveDecisionReceipt(
            window_id=window_id,
            decision="send" if should_send and latency_ok else "pass",
            guardrail_allowed=guard.allowed,
            guardrail_reason=guard.reason,
            latency_ms=round(latency_ms, 2),
            latency_ok=latency_ok,
            predicted_send_uplift=send_eval.net_uplift,
            predicted_pass_uplift=pass_eval.net_uplift,
            tts_chunks=tts_chunks if latency_ok else (),
            decision_ms=round(decision_ms, 2) if decision_ms is not None else None,
            chat_velocity_per_min=metrics.chat_velocity_per_min,
            laugh_burst_ratio=metrics.laugh_burst_ratio,
            window_end_sec=now_sec,
            window_sec=metrics.window_sec,
            message_count=metrics.message_count,
            laugh_hits=metrics.laugh_hits,
            tension_hits=metrics.tension_hits,
            is_synthetic=self.is_synthetic,
            latency_source=latency_source,
        )
        self.decisions.append(receipt)
        return receipt

    def build_model_prompt(self, *, window_id: str, now_sec: float) -> str:
        """Policy prompt built from window metrics only (no chat text, no author ids)."""
        return self._format_prompt(self.aggregator.summarize(window_id=window_id, now_sec=now_sec))

    @staticmethod
    def _format_prompt(m: WindowMetrics) -> str:
        return (
            "You are the co-host policy for a YouTube Live stream. Respond with strict JSON only: "
            '{"action": "pass", "message": ""} if silence is better, or '
            '{"action": "send", "message": "<one short spoken line under 120 characters>"}.\n'
            f"window_sec={m.window_sec}; message_count={m.message_count}; "
            f"chat_velocity_per_min={m.chat_velocity_per_min}; laugh_burst_ratio={m.laugh_burst_ratio}; "
            f"sentiment_tension={m.sentiment_tension}"
        )

    def decide_with_model(
        self,
        *,
        window_id: str,
        now_sec: float,
        generate: Callable[[str], str],
        clock: Callable[[], float] = time.perf_counter,
        baseline_retention: float = 0.8,
    ) -> LiveDecisionReceipt:
        """Call the model, time that call, and decide.

        Time generation separately and enforce the deadline through
        text preparation, before publishing the receipt. Only a valid JSON
        `send` with a non-empty message can speak; a `pass`, unparseable output
        or a raised error is a pass.
        """
        decision_start = clock()
        metrics = self.aggregator.summarize(window_id=window_id, now_sec=now_sec)
        prompt = self._format_prompt(metrics)
        started = clock()
        error = None
        raw = ""
        try:
            raw = generate(prompt)
        except Exception as exc:  # noqa: BLE001 - a failed call must still produce a receipt
            error = exc
        latency_ms = (clock() - started) * 1000.0

        message = ""
        force_reason = "model_error" if error is not None else "invalid_model_output"
        if error is None:
            try:
                parsed = json.loads(raw)
            except (json.JSONDecodeError, TypeError):
                parsed = None
            if isinstance(parsed, dict) and isinstance(parsed.get("message"), str):
                message = parsed["message"].strip()
                if parsed.get("action") == "send" and message:
                    force_reason = None
                elif parsed.get("action") == "pass" and not message:
                    force_reason = "model_pass"
        return self._evaluate_snapshot(
            metrics=metrics,
            now_sec=now_sec,
            candidate_text=message,
            latency_ms=latency_ms,
            baseline_retention=baseline_retention,
            should_intervene_hint=force_reason is None,
            force_pass_reason=force_reason,
            latency_source="measured_model_call",
            elapsed_ms=lambda: (clock() - decision_start) * 1000.0,
        )

    def record_followup_outcome(
        self,
        *,
        window_id: str,
        followup_window_sec: float,
        observed_laugh_delta: float,
        observed_velocity_delta: float,
        observed_retention_delta: float,
    ) -> RealOutcomeRecord:
        if not 10.0 <= followup_window_sec <= 60.0:
            raise ValueError("followup_window_sec must be between 10.0 and 60.0 seconds")
        record = RealOutcomeRecord(
            window_id=window_id,
            followup_window_sec=followup_window_sec,
            observed_laugh_delta=round(observed_laugh_delta, 4),
            observed_velocity_delta=round(observed_velocity_delta, 4),
            observed_retention_delta=round(observed_retention_delta, 4),
            is_synthetic=self.is_synthetic,
        )
        self.outcomes.append(record)
        return record

    def export_zero_pii_jsonl(self, path: Path) -> int:
        """Write zero-PII decision and outcome records to JSONL."""
        path.parent.mkdir(parents=True, exist_ok=True)
        rows: list[dict[str, object]] = []
        for d in self.decisions:
            payload = asdict(d)
            # Strip spoken text from log to maintain strict zero-PII telemetry
            payload["tts_chunk_count"] = len(d.tts_chunks)
            payload["first_chunk_ms"] = (
                d.tts_chunks[0].estimated_start_ms if d.tts_chunks else None
            )
            payload.pop("tts_chunks", None)
            rows.append({"record_type": "decision", **payload})
        for o in self.outcomes:
            rows.append({"record_type": "outcome", **asdict(o)})

        with path.open("w", encoding="utf-8") as f:
            for row in rows:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
        return len(rows)
