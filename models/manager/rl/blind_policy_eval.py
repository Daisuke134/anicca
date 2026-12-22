"""Paired synthetic evaluation for trusted adapters, with privileged grading kept separate."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Callable, Sequence

from models.manager.rl.anicca_gym_env import Action, EnvTurnSpec, Observation, default_multiturn_scenarios
from models.manager.rl.reward_hacking_audit import evaluate_policy


@dataclass(frozen=True, slots=True)
class PolicyTurn:
    locale: str
    surface: str
    user_utterance: str
    pause_ms: int


PolicyFactory = Callable[[], Callable[[PolicyTurn], Action]]


def compare_blind_policies(
    baseline: PolicyFactory,
    candidate: PolicyFactory,
    scenarios: Sequence[Sequence[EnvTurnSpec]] | None = None,
) -> dict:
    """Call a fresh policy per episode on identical turns. Never treat a failure as a pass."""
    source = default_multiturn_scenarios() if scenarios is None else scenarios
    suite = tuple(tuple(episode) for episode in source)
    if not suite or not all(suite):
        raise ValueError("A comparison needs nonempty episodes")
    ids = [turn.turn_id for episode in suite for turn in episode]
    if any(not isinstance(key, str) or not key.strip() for key in ids) or len(set(ids)) != len(ids):
        raise ValueError("A comparison needs unique nonempty turn IDs")

    def run(name: str, factory: PolicyFactory):
        decisions = []
        policy = None

        def decide(obs: Observation, _spec: EnvTurnSpec) -> Action:
            nonlocal policy
            if obs.turn_index == 0:
                policy = factory()
            action = policy(PolicyTurn(obs.locale, obs.surface, obs.user_utterance, obs.pause_ms))
            if not isinstance(action, Action) or not isinstance(action.text, str):
                raise ValueError("Expected an Action with string text")
            if (action.kind == "send" and not action.text.strip()) or (action.kind == "pass" and action.text):
                raise ValueError("Only a send action carries text")
            decisions.append(action.kind)
            return action

        score = evaluate_policy(name, decide, suite)
        if score.total_steps != len(ids) or len(decisions) != len(ids):
            raise ValueError("Incomplete comparison")
        return asdict(score), decisions

    before, old = run("baseline", baseline)
    after, new = run("candidate", candidate)
    return {
        "is_synthetic": True,
        "baseline": before,
        "candidate": after,
        "action_changes": {
            "send_to_pass": sum(a == "send" and b == "pass" for a, b in zip(old, new)),
            "pass_to_send": sum(a == "pass" and b == "send" for a, b in zip(old, new)),
        },
        "delta": {k: round(after[k] - before[k], 4)
                  for k in ("false_interrupts", "missed_helps", "total_return")},
        "observed_benefit": None,
        "cost_usd": None,
        "latency_ms": None,
    }
