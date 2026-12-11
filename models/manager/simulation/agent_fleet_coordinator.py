"""R-15 (Co-Coding Transfer): Multi-Agent Coordination via `send_message` / `pass`.

Applies Ampersand-style two-tool coordination to Anicca's agent fleet to suppress
duplicate/conflicting dispatches and reduce wasted compute while preserving PR velocity.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence


@dataclass(frozen=True)
class FleetTaskEvent:
    task_id: str
    target_path: str
    active_owners: tuple[str, ...]
    ci_failing: bool
    estimated_cost_usd: float


@dataclass(frozen=True)
class CoordinationDecision:
    task_id: str
    tool: str  # "send_message" | "pass"
    reason: str
    cost_saved_usd: float


def decide_fleet_coordination(event: FleetTaskEvent) -> CoordinationDecision:
    """Pass if another agent already owns the path and CI is green; otherwise dispatch."""
    if event.active_owners and not event.ci_failing:
        return CoordinationDecision(
            task_id=event.task_id,
            tool="pass",
            reason="already_owned_and_green",
            cost_saved_usd=round(event.estimated_cost_usd, 4),
        )
    return CoordinationDecision(
        task_id=event.task_id,
        tool="send_message",
        reason="ci_recovery" if event.ci_failing else "unclaimed_task",
        cost_saved_usd=0.0,
    )


def evaluate_fleet_coordination(events: Sequence[FleetTaskEvent]) -> dict[str, object]:
    decisions = [decide_fleet_coordination(e) for e in events]
    total_baseline_cost = sum(e.estimated_cost_usd for e in events)
    total_saved = sum(d.cost_saved_usd for d in decisions)
    pass_count = sum(1 for d in decisions if d.tool == "pass")
    return {
        "n_events": len(events),
        "dispatched": len(events) - pass_count,
        "passed_duplicates": pass_count,
        "baseline_cost_usd": round(total_baseline_cost, 4),
        "saved_cost_usd": round(total_saved, 4),
        "cost_reduction_pct": round((total_saved / total_baseline_cost) * 100.0, 2) if total_baseline_cost > 0 else 0.0,
    }
