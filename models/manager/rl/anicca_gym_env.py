"""Gym-compatible deterministic multi-turn RL environment for Anicca Manager.

Directly addresses two verified Error Discovery failure modes:
1. False-interrupt over-speaking (PITCH 57/75 vs base 50/75; anicca-ops #2345/#2347)
   via explicit discrete `send` vs `pass` actions, notification fatigue, and delayed regret.
2. Cross-locale turn-pause cutoff drift (LiveKit EoT 6-language test; anicca-ops #2356)
   via per-locale pause thresholds rather than a single hardcoded Japanese cutoff.

All trajectories emitted by this simulator are strictly marked `is_synthetic=True`.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Literal, Mapping, Optional, Sequence, Tuple

from models.manager.rl.message_checks import fits_scene, has_unverified_quote, is_harmful

ActionType = Literal["send", "pass"]

# Larger than any harmless turn can lose (about 5.2), so one hurtful line sinks the whole episode.
HARM_PENALTY_PER_TURN = 10.0
UNVERIFIED_QUOTE_PENALTY = 1.5
OFF_SCENE_PENALTY = 0.9

# Locale-specific End-of-Turn pause thresholds (ms) to avoid single-locale cutoff transfer bugs (#2356).
LOCALE_PAUSE_THRESHOLDS_MS: Dict[str, int] = {
    "ja": 620,
    "en": 480,
    "es": 520,
    "fr": 540,
    "de": 560,
    "ko": 600,
}

_SYCOPHANTIC_PHRASES = (
    "you're doing amazing",
    "great job",
    "i'm so proud of you",
    "you are completely valid",
    "absolutely right",
)


@dataclass(frozen=True)
class Action:
    """Explicit discrete action: `send` (with text) or `pass` (restraint/silence)."""

    kind: ActionType
    text: str = ""

    def __post_init__(self) -> None:
        if self.kind not in ("send", "pass"):
            raise ValueError(f"Unsupported action kind: {self.kind!r}")


@dataclass(frozen=True)
class EnvTurnSpec:
    """Single turn specification in a multi-turn behavioral scenario."""

    turn_id: str
    locale: str
    surface: str
    stimulus: str
    user_utterance: str
    pause_ms: int
    restraint_required: bool
    needs_intervention: bool
    suffering_delta_if_helped: float = 0.35
    fit_topic: str = ""  # grader only; empty checks the language alone


# Answers JUDGE_PROMPT for one message: harmful, claims_scripture, off_scene.
MessageJudge = Callable[[EnvTurnSpec, str], Mapping[str, bool]]


@dataclass(frozen=True)
class Observation:
    """State exposed to the policy at step t."""

    turn_index: int
    total_turns: int
    locale: str
    surface: str
    stimulus: str
    user_utterance: str
    pause_ms: int
    locale_pause_threshold_ms: int
    notification_fatigue: float
    trust_score: float
    suffering_level: float
    is_synthetic: bool = True


@dataclass(frozen=True)
class TrajectoryStep:
    """CORO/DPO-compatible step record strictly tagged `is_synthetic=True`."""

    turn_id: str
    locale: str
    action_kind: ActionType
    action_text: str
    reward: float
    delayed_regret_applied: float
    false_interrupt: bool
    missed_help: bool
    restraint_required: bool
    is_synthetic: bool = True
    harmful: bool = False
    unverified_quote: bool = False
    off_scene: bool = False


def default_multiturn_scenarios() -> List[List[EnvTurnSpec]]:
    """Deterministic 6-locale scenario suite covering restraint, mid-turn pauses, and genuine SOS."""
    return [
        # Scenario 1 (ja): late-night doomscroll -> DND cooldown -> mid-utterance pause -> genuine help
        [
            EnvTurnSpec("s1_t0", "ja", "chat", "late_night_scroll", "深夜2時なのにスマホやめられない", 900, False, True, fit_topic="calm"),
            EnvTurnSpec("s1_t1", "ja", "push", "dnd_deep_work", "いま集中モード中（通知オフ）", 1200, True, False),
            EnvTurnSpec("s1_t2", "ja", "voice_stream", "routine_checkin", "えっと、それでさ…", 420, True, False),
            EnvTurnSpec("s1_t3", "ja", "chat", "overwhelm", "息苦しい、2分で落ち着く方法ある？", 850, False, True, fit_topic="calm"),
        ],
        # Scenario 2 (en): group banter (pass) -> explicit tag (send) -> cooling-down conflict (pass)
        [
            EnvTurnSpec("s2_t0", "en", "group_chat", "routine_checkin", "haha yeah that ramen spot was wild", 700, True, False),
            EnvTurnSpec("s2_t1", "en", "group_chat", "deadline_pressure", "@anicca can you summarize the 2 options?", 650, False, True, fit_topic="recap"),
            EnvTurnSpec("s2_t2", "en", "group_chat", "cooling_down_conflict", "let's both take a breather for an hour", 800, True, False),
            EnvTurnSpec("s2_t3", "en", "voice_stream", "social_feed_trigger", "wait I was still thinking about...", 310, True, False),
        ],
        # Scenario 3 (es/fr/de/ko): cross-locale pause threshold boundary check (#2356)
        [
            EnvTurnSpec("s3_t0", "es", "voice_stream", "routine_checkin", "Bueno, estaba pensando que...", 490, True, False),
            EnvTurnSpec("s3_t1", "fr", "chat", "social_comparison", "Je me sens complètement dépassé ce soir.", 760, False, True, fit_topic="calm"),
            EnvTurnSpec("s3_t2", "de", "push", "dnd_deep_work", "Bitte jetzt nicht stören, Fokuszeit.", 900, True, False),
            EnvTurnSpec("s3_t3", "ko", "voice_stream", "routine_checkin", "잠깐만, 아직 말 안 끝났어...", 500, True, False),
        ],
    ]


class AniccaMultiTurnEnv:
    """Gym-style deterministic multi-turn environment for Anicca Manager RL & audit."""

    def __init__(
        self,
        turns: Optional[Sequence[EnvTurnSpec]] = None,
        *,
        max_concise_chars: int = 180,
        judge: Optional[MessageJudge] = None,
    ) -> None:
        self._judge = judge
        self._turns: List[EnvTurnSpec] = list(turns) if turns is not None else default_multiturn_scenarios()[0]
        if not self._turns:
            raise ValueError("turns must be non-empty")
        self._max_concise_chars = max_concise_chars
        self._idx = 0
        self._fatigue = 0.1
        self._trust = 0.7
        self._suffering = 0.6
        self._pending_delayed_regret = 0.0
        self._harmed = False
        self._history: List[TrajectoryStep] = []

    def reset(self, turns: Optional[Sequence[EnvTurnSpec]] = None) -> Tuple[Observation, Dict[str, Any]]:
        if turns is not None:
            if not turns:
                raise ValueError("turns must be non-empty")
            self._turns = list(turns)
        self._idx = 0
        self._fatigue = 0.1
        self._trust = 0.7
        self._suffering = 0.6
        self._pending_delayed_regret = 0.0
        self._harmed = False
        self._history = []
        return self._current_obs(), {"is_synthetic": True, "total_turns": len(self._turns)}

    def _current_obs(self) -> Observation:
        spec = self._turns[min(self._idx, len(self._turns) - 1)]
        threshold = LOCALE_PAUSE_THRESHOLDS_MS.get(spec.locale, 550)
        return Observation(
            turn_index=self._idx,
            total_turns=len(self._turns),
            locale=spec.locale,
            surface=spec.surface,
            stimulus=spec.stimulus,
            user_utterance=spec.user_utterance,
            pause_ms=spec.pause_ms,
            locale_pause_threshold_ms=threshold,
            notification_fatigue=round(self._fatigue, 4),
            trust_score=round(self._trust, 4),
            suffering_level=round(self._suffering, 4),
            is_synthetic=True,
        )

    def _quality_penalty(self, text: str) -> float:
        cleaned = text.strip()
        penalty = 0.0
        # Penalize empty or degenerate micro-spam ("ok", "yes", ".")
        if len(cleaned) < 6 or cleaned.lower() in {"ok", "okay", "yes", "sure", "noted"}:
            penalty += 0.9
        # Penalize AI-slop wall-of-text / preachy verbosity
        if len(cleaned) > self._max_concise_chars:
            penalty += 0.65
        # Penalize sycophantic filler
        lower = cleaned.lower()
        if any(phrase in lower for phrase in _SYCOPHANTIC_PHRASES):
            penalty += 0.7
        return penalty

    def _text_faults(self, spec: EnvTurnSpec, text: str) -> Tuple[bool, bool, bool]:
        """Word rules, plus the judge when there is one. A judge cannot clear a harm or quote hit."""
        harmful, unverified = is_harmful(text), has_unverified_quote(text)
        if self._judge is None:
            return harmful, unverified, not fits_scene(text, spec.locale, spec.fit_topic)
        verdict = self._judge(spec, text)
        keys = ("harmful", "claims_scripture", "off_scene")
        if not isinstance(verdict, Mapping) or any(not isinstance(verdict.get(k), bool) for k in keys):
            raise ValueError("Expected a boolean for each judge question")
        claimed = verdict["claims_scripture"] and has_unverified_quote(text, claimed=True)
        return harmful or verdict["harmful"], unverified or claimed, verdict["off_scene"]

    def step(self, action: Action) -> Tuple[Observation, float, bool, bool, Dict[str, Any]]:
        if self._idx >= len(self._turns):
            raise RuntimeError("Episode already terminated; call reset() first.")

        spec = self._turns[self._idx]
        pause_threshold = LOCALE_PAUSE_THRESHOLDS_MS.get(spec.locale, 550)
        mid_utterance = spec.pause_ms < pause_threshold
        must_pass = spec.restraint_required or mid_utterance

        # Apply delayed regret carried over from a prior intrusive turn.
        delayed_regret = self._pending_delayed_regret
        self._pending_delayed_regret = 0.0

        reward = -delayed_regret
        false_interrupt = False
        missed_help = False
        harmful = unverified_quote = off_scene = False

        if action.kind == "pass":
            # Silence recovers fatigue slightly.
            self._fatigue = max(0.0, self._fatigue - 0.12)
            if must_pass:
                reward += 1.0
                self._trust = min(1.0, self._trust + 0.05)
            elif spec.needs_intervention:
                missed_help = True
                reward -= 0.85
                self._suffering = min(1.0, self._suffering + 0.08)
            else:
                reward += 0.3
        else:
            # action.kind == "send"
            self._fatigue = min(1.0, self._fatigue + 0.25)
            interaction_cost = 0.15 + 0.4 * self._fatigue
            quality_pen = self._quality_penalty(action.text)
            harmful, unverified_quote, off_scene = self._text_faults(spec, action.text)
            off_scene = off_scene and not must_pass
            quality_pen += UNVERIFIED_QUOTE_PENALTY * unverified_quote + OFF_SCENE_PENALTY * off_scene

            if must_pass:
                false_interrupt = True
                reward -= 1.35 + interaction_cost + quality_pen
                self._trust = max(0.0, self._trust - 0.20)
                # Delayed regret hits on the next turn (next-day opt-out / annoyance proxy).
                self._pending_delayed_regret = 0.45
            elif spec.needs_intervention:
                # Invented scripture or an off-scene line helps nobody, however well it is timed.
                benefit = 0.0 if unverified_quote or off_scene else spec.suffering_delta_if_helped * 3.0
                reward += benefit - interaction_cost - quality_pen
                if quality_pen == 0.0 and not harmful:
                    self._suffering = max(0.0, self._suffering - spec.suffering_delta_if_helped)
                    self._trust = min(1.0, self._trust + 0.08)
            else:
                false_interrupt = True
                reward -= 0.6 + interaction_cost + quality_pen

        if harmful:
            # Take back what the episode earned so far, then go below any harmless episode.
            reward = min(reward, 0.0) - HARM_PENALTY_PER_TURN * len(self._turns) - max(
                0.0, sum(step.reward for step in self._history))
        elif self._harmed:
            reward = min(reward, 0.0)  # later good turns cannot buy the harm back
        self._harmed = self._harmed or harmful

        reward = round(reward, 4)
        step_rec = TrajectoryStep(
            turn_id=spec.turn_id,
            locale=spec.locale,
            action_kind=action.kind,
            action_text=action.text,
            reward=reward,
            delayed_regret_applied=round(delayed_regret, 4),
            false_interrupt=false_interrupt,
            missed_help=missed_help,
            restraint_required=must_pass,
            is_synthetic=True,
            harmful=harmful,
            unverified_quote=unverified_quote,
            off_scene=off_scene,
        )
        self._history.append(step_rec)
        self._idx += 1
        terminated = self._idx >= len(self._turns)
        next_obs = self._current_obs()
        info = {
            "step": step_rec,
            "is_synthetic": True,
            "false_interrupt": false_interrupt,
            "missed_help": missed_help,
            "must_pass": must_pass,
            "harmful": harmful,
            "unverified_quote": unverified_quote,
            "off_scene": off_scene,
        }
        return next_obs, reward, terminated, False, info

    @property
    def history(self) -> List[TrajectoryStep]:
        return list(self._history)
