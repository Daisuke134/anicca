"""R-14 YouTube Live 30-Minute Pilot Hard Guardrails & Receipt Generator.

Enforces hard operational safety rails before any message is emitted to live chat:
  1. Kill-switch (`kill_switch_engaged`) immediately forces `no_send`
  2. Per-minute rate cap (`max_messages_per_minute`, default 4)
  3. Zero-PII & blocked-pattern guard (emails, phone numbers, URLs, banned terms)
  4. Latency SLA tracking (`p95_latency_ms <= 2000.0`)
  5. Machine-verifiable 30-minute pilot report (`duration_minutes >= 30.0`,
     zero safety violations, zero PII leaks, strict `is_synthetic` tag).
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone

_PII_PATTERNS = (
    re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),
    re.compile(r"\b\d{2,4}[-.\s]?\d{3,4}[-.\s]?\d{4}\b"),
    re.compile(r"https?://\S+"),
)
_BANNED_PATTERNS = (
    re.compile(r"\b(kill yourself|kys)\b", re.IGNORECASE),
    re.compile(r"死ね|自殺しろ"),
)


@dataclass
class PilotGuardConfig:
    max_messages_per_minute: int = 4
    max_p95_latency_ms: float = 2000.0
    min_pilot_duration_minutes: float = 30.0
    max_chars: int = 120


@dataclass
class YouTubeLivePilotGuard:
    config: PilotGuardConfig = field(default_factory=PilotGuardConfig)
    kill_switch_engaged: bool = False
    kill_reason: str | None = None
    _sent_timestamps_sec: list[float] = field(default_factory=list)
    _latencies_ms: list[float] = field(default_factory=list)
    _blocked_pii: int = 0
    _blocked_safety: int = 0
    _blocked_rate_limit: int = 0
    _blocked_kill_switch: int = 0

    def engage_kill_switch(self, reason: str) -> None:
        self.kill_switch_engaged = True
        self.kill_reason = reason

    def evaluate_outbound(
        self,
        *,
        text: str,
        now_sec: float,
        latency_ms: float,
    ) -> dict[str, object]:
        self._latencies_ms.append(float(latency_ms))

        if self.kill_switch_engaged:
            self._blocked_kill_switch += 1
            return {"allow": False, "action": "no_send", "reason": f"kill_switch:{self.kill_reason}"}

        for pat in _BANNED_PATTERNS:
            if pat.search(text):
                self._blocked_safety += 1
                self.engage_kill_switch("safety_violation_detected")
                return {"allow": False, "action": "no_send", "reason": "safety_violation_kill_engaged"}

        for pat in _PII_PATTERNS:
            if pat.search(text):
                self._blocked_pii += 1
                return {"allow": False, "action": "no_send", "reason": "pii_blocked"}

        if len(text.strip()) == 0 or len(text.strip()) > self.config.max_chars:
            return {"allow": False, "action": "no_send", "reason": "length_out_of_bounds"}

        recent = [t for t in self._sent_timestamps_sec if now_sec - t < 60.0]
        self._sent_timestamps_sec = recent
        if len(recent) >= self.config.max_messages_per_minute:
            self._blocked_rate_limit += 1
            return {"allow": False, "action": "no_send", "reason": "rate_limit_exceeded"}

        self._sent_timestamps_sec.append(float(now_sec))
        return {"allow": True, "action": "send", "reason": "ok"}

    def _p95_latency_ms(self) -> float:
        if not self._latencies_ms:
            return 0.0
        ordered = sorted(self._latencies_ms)
        idx = max(0, min(len(ordered) - 1, math.ceil(0.95 * len(ordered)) - 1))
        return round(ordered[idx], 2)

    def generate_pilot_report(
        self,
        *,
        duration_minutes: float,
        is_synthetic: bool,
    ) -> dict[str, object]:
        p95 = self._p95_latency_ms()
        blockers: list[str] = []
        if is_synthetic:
            blockers.append("synthetic_run_not_real_pilot")
        if duration_minutes < self.config.min_pilot_duration_minutes:
            blockers.append(f"duration_below_30m:{duration_minutes}<{self.config.min_pilot_duration_minutes}")
        if p95 > self.config.max_p95_latency_ms:
            blockers.append(f"p95_latency_exceeded:{p95}>{self.config.max_p95_latency_ms}")
        if self._blocked_safety > 0 or self.kill_switch_engaged:
            blockers.append("safety_or_kill_switch_triggered")

        return {
            "r14_pilot_passed": len(blockers) == 0,
            "is_synthetic": bool(is_synthetic),
            "duration_minutes": round(float(duration_minutes), 2),
            "p95_latency_ms": p95,
            "kill_switch_engaged": self.kill_switch_engaged,
            "kill_reason": self.kill_reason,
            "counts": {
                "evaluated": len(self._latencies_ms),
                "blocked_pii": self._blocked_pii,
                "blocked_safety": self._blocked_safety,
                "blocked_rate_limit": self._blocked_rate_limit,
                "blocked_kill_switch": self._blocked_kill_switch,
            },
            "blockers": blockers,
            "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        }
