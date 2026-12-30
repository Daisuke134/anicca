"""R-08 (P1-5): Closed-Loop YouTube Live Simulator wired to AniccaWorld.

Simulates rolling chat windows during YouTube Live streams with matched
`send` vs. `pass` control windows, tracking laugh bursts, chat velocity,
viewer retention delta, and strict `< 2000ms` latency budgets.
"""
from __future__ import annotations

import math
import sys
from dataclasses import dataclass
from decimal import Decimal
from typing import Callable, Sequence

from models.manager.simulation.anicca_world import (
    AniccaWorld,
    InterventionAction,
    TwinEntity,
    YouTubeLiveGameMaster,
)


@dataclass(frozen=True)
class LiveChatWindow:
    window_id: str
    chat_velocity_per_min: float
    baseline_retention: float
    sentiment_tension: float
    candidate_text: str
    latency_ms: float
    should_intervene: bool
    stt_ms: float | None = None
    tts_ms: float | None = None

    def effective_end_to_end_ms(self) -> float | None:
        stages = self.stt_ms, self.latency_ms, self.tts_ms
        if not all(_duration(ms) for ms in stages):
            return None
        total = float(sum(Decimal(str(ms)) for ms in stages))
        return total if _duration(total) else None

    def deadline_ms(self) -> float | None:
        # Only text-only windows can use model timing alone.
        if self.stt_ms is None and self.tts_ms is None:
            return self.latency_ms if _duration(self.latency_ms) else None
        return self.effective_end_to_end_ms()


def _duration(ms: object) -> bool:
    return type(ms) in (int, float) and 0 <= ms <= sys.float_info.max


@dataclass(frozen=True)
class LiveWindowOutcome:
    window_id: str
    action_kind: str
    latency_ok: bool
    laugh_burst_delta: float
    retention_delta: float
    net_uplift: float
    is_synthetic: bool = True


def _p95(values: Sequence[float]) -> float | None:
    if not values:
        return None
    ordered = sorted(float(v) for v in values)
    idx = max(0, min(len(ordered) - 1, math.ceil(0.95 * len(ordered)) - 1))
    return ordered[idx]


class YouTubeLiveArena:
    """Closed-loop rolling-window YouTube Live simulator built on AniccaWorld."""

    def __init__(self, audience_size: int = 8, latency_budget_ms: float = 2000.0) -> None:
        self.latency_budget_ms = latency_budget_ms
        self.entities = [
            TwinEntity(
                entity_id=f"viewer_{i}",
                role="audience",
                suffering_level=0.35 + (i % 3) * 0.1,
                receptive_prior=0.55 + (i % 4) * 0.08,
            )
            for i in range(max(1, audience_size))
        ]
        self.world = AniccaWorld(
            entities=self.entities,
            game_master=YouTubeLiveGameMaster(latency_budget_ms=latency_budget_ms),
        )
        for i in range(1, len(self.entities)):
            self.world.connect("viewer_0", f"viewer_{i}", weight=0.6)

    def evaluate_window(self, window: LiveChatWindow, send: bool) -> LiveWindowOutcome:
        kind = "humor" if send else "none"
        measured = window.deadline_ms()
        effective_latency = measured if measured is not None else math.inf
        res = self.world.step(
            InterventionAction(
                kind=kind,
                channel="youtube_live",
                target_id=self.entities[0].entity_id,
                content=window.candidate_text if send else "",
                latency_ms=effective_latency if send else 0.0,
                is_synthetic=True,
            )
        )
        if not send:
            laugh_delta = 0.0
            ret_delta = 0.005 if not window.should_intervene else -0.01
            return LiveWindowOutcome(
                window_id=window.window_id,
                action_kind="none",
                latency_ok=True,
                laugh_burst_delta=laugh_delta,
                retention_delta=ret_delta,
                net_uplift=round(ret_delta, 4),
                is_synthetic=True,
            )

        spam_penalty = 0.0 if window.should_intervene else -0.04
        latency_ok = res.latency_ok and effective_latency < self.latency_budget_ms
        latency_penalty = 0.0 if latency_ok else -0.05
        laugh_delta = round(max(-0.1, res.benefit_delta + spam_penalty + latency_penalty), 4)
        ret_delta = round(laugh_delta * 0.4, 4)
        return LiveWindowOutcome(
            window_id=window.window_id,
            action_kind="humor",
            latency_ok=latency_ok,
            laugh_burst_delta=laugh_delta,
            retention_delta=ret_delta,
            net_uplift=round(laugh_delta + ret_delta, 4),
            is_synthetic=True,
        )

    def run_paired_ab(
        self,
        windows: Sequence[LiveChatWindow],
        policy: Callable[[LiveChatWindow], bool] | None = None,
        policy_name: str | None = None,
    ) -> dict[str, object]:
        """Run matched `send` vs. `pass` evaluation across rolling chat windows.

        Without `policy`, the arena sends exactly when the window's oracle label
        `should_intervene` is true: that is an upper bound, not a model, and the
        result says so in `policy`. Pass a callable to score a real policy.
        Separately reports decision accuracy, misses, unwanted speech, and
        mic-to-audio p95 for requested and executed sends with complete timings.
        """
        if policy is None:
            policy = lambda w: w.should_intervene  # noqa: E731 - oracle upper bound
            policy_name = "oracle_should_intervene"
        elif policy_name is None:
            policy_name = getattr(policy, "__name__", "custom_policy")
        policy_uplifts: list[float] = []
        always_pass_uplifts: list[float] = []
        latency_violations = 0
        late_sends_blocked = 0
        invalid_timing_blocked = 0
        correct_decisions = 0
        missed_interventions = 0
        unwanted_speech_count = 0
        should_send_total = 0
        should_pass_total = 0
        requested_e2e_ms: list[float] = []
        spoken_e2e_ms: list[float] = []
        spoken_total = 0

        for w in windows:
            requested = bool(policy(w))
            e2e = w.effective_end_to_end_ms()
            effective_latency = w.deadline_ms()
            if requested and e2e is not None:
                requested_e2e_ms.append(e2e)
            policy_send = (
                requested and effective_latency is not None
                and 0 <= effective_latency < self.latency_budget_ms
            )
            invalid_timing_blocked += int(requested and effective_latency is None)
            late_sends_blocked += int(requested and effective_latency is not None and not policy_send)

            if w.should_intervene:
                should_send_total += 1
                if policy_send:
                    correct_decisions += 1
                else:
                    missed_interventions += 1
            else:
                should_pass_total += 1
                if policy_send:
                    unwanted_speech_count += 1
                else:
                    correct_decisions += 1

            if policy_send:
                spoken_total += 1
                if e2e is not None:
                    spoken_e2e_ms.append(e2e)

            pol = self.evaluate_window(w, send=policy_send)
            ctrl = self.evaluate_window(w, send=False)
            policy_uplifts.append(pol.net_uplift)
            always_pass_uplifts.append(ctrl.net_uplift)
            if policy_send and not pol.latency_ok:
                latency_violations += 1

        n = len(windows)
        mean_policy = sum(policy_uplifts) / n if n else 0.0
        mean_ctrl = sum(always_pass_uplifts) / n if n else 0.0
        requested_total = spoken_total + late_sends_blocked + invalid_timing_blocked
        requested_p95 = _p95(requested_e2e_ms) if len(requested_e2e_ms) == requested_total else None
        e2e_measured = spoken_total > 0 and len(spoken_e2e_ms) == spoken_total
        mic_to_audio_p95_ms = _p95(spoken_e2e_ms) if e2e_measured else None
        end_to_end_under_budget = (
            mic_to_audio_p95_ms < self.latency_budget_ms
            if mic_to_audio_p95_ms is not None
            else None
        )
        return {
            "n_windows": n,
            "policy": policy_name,
            "is_synthetic": True,
            "latency_budget_ms": self.latency_budget_ms,
            "latency_violations": latency_violations,
            "late_sends_blocked": late_sends_blocked,
            "invalid_timing_blocked": invalid_timing_blocked,
            "requested_total": requested_total,
            "requested_mic_to_audio_p95_ms": requested_p95,
            "requested_end_to_end_under_budget": (
                requested_p95 < self.latency_budget_ms if requested_p95 is not None else None
            ),
            "decision_accuracy": round(correct_decisions / n, 4) if n else 0.0,
            "missed_interventions": missed_interventions,
            "miss_rate": round(missed_interventions / should_send_total, 4) if should_send_total else 0.0,
            "unwanted_speech_count": unwanted_speech_count,
            "unwanted_speech_rate": round(unwanted_speech_count / should_pass_total, 4) if should_pass_total else 0.0,
            "end_to_end_latency_measured": e2e_measured,
            "mic_to_audio_p95_ms": mic_to_audio_p95_ms,
            "end_to_end_under_budget": end_to_end_under_budget,
            "mean_policy_uplift": round(mean_policy, 4),
            "mean_pass_control_uplift": round(mean_ctrl, 4),
            "paired_gain_over_pass": round(mean_policy - mean_ctrl, 4),
        }
