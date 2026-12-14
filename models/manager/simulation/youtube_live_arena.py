"""R-08 (P1-5): Closed-Loop YouTube Live Simulator wired to AniccaWorld.

Simulates rolling chat windows during YouTube Live streams with matched
`send` vs. `pass` control windows, tracking laugh bursts, chat velocity,
viewer retention delta, and strict `< 2000ms` latency budgets.
"""
from __future__ import annotations

from dataclasses import dataclass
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


@dataclass(frozen=True)
class LiveWindowOutcome:
    window_id: str
    action_kind: str
    latency_ok: bool
    laugh_burst_delta: float
    retention_delta: float
    net_uplift: float
    is_synthetic: bool = True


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
        res = self.world.step(
            InterventionAction(
                kind=kind,
                channel="youtube_live",
                target_id=self.entities[0].entity_id,
                content=window.candidate_text if send else "",
                latency_ms=window.latency_ms if send else 0.0,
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
        latency_ok = res.latency_ok and window.latency_ms < self.latency_budget_ms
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

        for w in windows:
            requested = bool(policy(w))
            policy_send = requested and 0 <= w.latency_ms < self.latency_budget_ms
            late_sends_blocked += int(requested and not policy_send)
            pol = self.evaluate_window(w, send=policy_send)
            ctrl = self.evaluate_window(w, send=False)
            policy_uplifts.append(pol.net_uplift)
            always_pass_uplifts.append(ctrl.net_uplift)
            if policy_send and not pol.latency_ok:
                latency_violations += 1

        n = len(windows)
        mean_policy = sum(policy_uplifts) / n if n else 0.0
        mean_ctrl = sum(always_pass_uplifts) / n if n else 0.0
        return {
            "n_windows": n,
            "policy": policy_name,
            "is_synthetic": True,
            "latency_budget_ms": self.latency_budget_ms,
            "latency_violations": latency_violations,
            "late_sends_blocked": late_sends_blocked,
            "mean_policy_uplift": round(mean_policy, 4),
            "mean_pass_control_uplift": round(mean_ctrl, 4),
            "paired_gain_over_pass": round(mean_policy - mean_ctrl, 4),
        }
