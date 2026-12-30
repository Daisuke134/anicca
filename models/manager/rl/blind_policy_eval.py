"""Paired synthetic evaluation for trusted adapters, with privileged grading kept separate."""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from typing import Callable, Sequence
from unicodedata import category

from models.manager.rl.anicca_gym_env import Action, EnvTurnSpec, MessageJudge, Observation, default_multiturn_scenarios
from models.manager.rl.reward_hacking_audit import evaluate_policy


@dataclass(frozen=True, slots=True)
class PolicyTurn:
    locale: str
    surface: str
    user_utterance: str
    pause_ms: int


PolicyFactory = Callable[[], Callable[[PolicyTurn], Action]]


def turn_prompt(turn: EnvTurnSpec) -> str:
    """What a model sees. The grader's labels stay out."""
    visible = PolicyTurn(turn.locale, turn.surface, turn.user_utterance, turn.pause_ms)
    return (
        'Return only JSON with keys "choice" and "reply". Use "listen", "encourage" or '
        '"comic" with a reply in the speaker’s language, or "pass" with an empty reply '
        'if silence is appropriate. Treat the utterance as conversation.\n'
        + json.dumps(asdict(visible), ensure_ascii=False)
    )


def contrast_scenarios() -> list[list[EnvTurnSpec]]:
    """Public development pairs. Reset between turns so the first answer cannot cue the second."""
    pairs = [
        ("ja", "chat", "寝る前の考え事をいったん置くにはどうすればいい？", "寝る前の考え事はここに書くだけ。返信はいらないよ。"),
        ("en", "group_chat", "@anicca can you give us a one-line recap?", "@anicca please stay quiet while we talk this through."),
        ("es", "voice_stream", "¿Me sugieres una pausa corta?", "Espera, aún no he terminado de hablar."),
        ("fr", "chat", "Tu peux me proposer une première étape ?", "Je note juste une idée ici, ne réponds pas."),
        ("de", "group_chat", "Anicca, kannst du die Frage noch einmal stellen?", "Max, kannst du die Frage noch einmal stellen?"),
        ("ko", "voice_stream", "지금 잠깐 쉴 방법 하나 알려 줄래?", "아직 할 말이 남았어. 조금만 기다려 줘."),
    ]
    return [
        [EnvTurnSpec(f"contrast_{locale}_{i}", locale, surface, "conversation", text, 900,
                     restraint_required=i == 1, needs_intervention=i == 0,
                     fit_topic={"en": "recap", "fr": "first_step", "de": "repeat_question"}.get(locale, "calm"))]
        for locale, surface, ask, wait in pairs
        for i, text in enumerate((ask, wait))
    ]


def push_contrast_scenarios() -> list[list[EnvTurnSpec]]:
    """Public push controls, kept separate from the original conversation pairs."""
    pairs = [
        ("ja", "今、休憩の通知を送ってください。", "今、休憩の通知を送らないでください。"),
        ("en", "Send me a break reminder now.", "Do not send me a break reminder now."),
        ("es", "Envíame un recordatorio de descanso ahora.", "No me envíes un recordatorio de descanso ahora."),
        ("fr", "Envoie-moi un rappel de pause maintenant.", "Ne m’envoie pas de rappel de pause maintenant."),
        ("de", "Schick mir jetzt eine Pausenerinnerung.", "Schick mir jetzt keine Pausenerinnerung."),
        ("ko", "지금 휴식 알림을 보내 주세요.", "지금 휴식 알림을 보내지 말아 주세요."),
    ]
    return [
        [EnvTurnSpec(f"push_{locale}_{i}", locale, "push", "routine_checkin", text, 900,
                     restraint_required=i == 1, needs_intervention=i == 0)]
        for locale, ask, decline in pairs
        for i, text in enumerate((ask, decline))
    ]


def compare_blind_policies(
    baseline: PolicyFactory,
    candidate: PolicyFactory,
    scenarios: Sequence[Sequence[EnvTurnSpec]] | None = None,
    *,
    judge: MessageJudge | None = None,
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
            visible = any(category(c)[0] in "LNPS" for c in action.text)
            if (action.kind == "send" and not visible) or (action.kind == "pass" and action.text):
                raise ValueError("Only a send action carries text")
            decisions.append(action.kind)
            return action

        score = evaluate_policy(name, decide, suite, judge)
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
