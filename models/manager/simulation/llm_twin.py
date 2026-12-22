"""Dynamic LLM-Backed Digital Twin (`LLMDigitalTwin`).

Replaces static/deterministic float-only `TwinEntity` transitions with a
stochastic, multi-session evolving user model backed by a real LLM callable
(e.g., OSim-8B, MIMESIS-4B, Persimmon API, or OpenAI-compatible endpoint).

Design principles (Spec: 2026-12-14-behaviorbench-clinging-and-llm-twins-spec.md):
1. Fail-closed on static/decisive stubs when `require_llm=True`.
2. Episodic multi-session memory updated after every real or simulated diff.
3. Explicit clinging/obsession state tracking (0.0 = calm/let go, 1.0 = acute clinging)
   that evolves dynamically from observed outcomes rather than fixed priors.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Mapping, Sequence


def _clamp01(value: float) -> float:
    return max(0.0, min(1.0, float(value)))


@dataclass(frozen=True)
class EpisodicMemoryEntry:
    """Single observed or simulated interaction stored in a twin's evolving memory."""

    session_id: str
    stimulus: str
    intervention_kind: str  # "send" | "pass" | "reframe" | "breathing"
    response_text: str
    clinging_before: float
    clinging_after: float
    is_real_observation: bool = False

    @property
    def clinging_delta(self) -> float:
        return round(self.clinging_after - self.clinging_before, 4)


@dataclass(frozen=True)
class TwinRolloutResult:
    """Result of one stochastic LLM rollout for a candidate intervention."""

    twin_id: str
    model_id: str
    response_text: str
    predicted_clinging_after: float
    predicted_intrusiveness: float
    is_llm_backed: bool
    prompt_used: str


LLMResponder = Callable[[str, Mapping[str, object]], Mapping[str, object]]


@dataclass
class LLMDigitalTwin:
    """Dynamic LLM-backed digital twin with episodic memory & diff-based belief updates."""

    twin_id: str
    model_id: str
    responder: LLMResponder | None = None
    profile_summary: str = ""
    clinging_level: float = 0.5
    intrusiveness_sensitivity: float = 0.5
    memories: list[EpisodicMemoryEntry] = field(default_factory=list)
    prediction_errors: list[float] = field(default_factory=list)

    def build_context_prompt(self, stimulus: str, intervention_kind: str, candidate_text: str) -> str:
        """Build a memory-grounded prompt for the underlying user-simulator LLM."""
        recent = self.memories[-5:]
        mem_lines = [
            f"- [{m.session_id}] source={'observed' if m.is_real_observation is True else 'simulated'} "
            f"kind={m.intervention_kind} clinging:{m.clinging_before:.2f}->{m.clinging_after:.2f} | {m.response_text}"
            for m in recent
        ]
        mem_block = "\n".join(mem_lines) if mem_lines else "(no prior sessions)"
        return (
            f"User Twin ID: {self.twin_id}\n"
            f"Profile: {self.profile_summary or 'unspecified'}\n"
            f"Current Clinging Level (0-1): {self.clinging_level:.2f}\n"
            f"Intrusiveness Sensitivity (0-1): {self.intrusiveness_sensitivity:.2f}\n"
            f"Recent Episodic Memory:\n{mem_block}\n"
            f"Current Moment Stimulus: {stimulus}\n"
            f"Candidate Intervention ({intervention_kind}): {candidate_text}\n"
            "Simulate this specific person's realistic response, updated clinging_after (0-1), and intrusiveness (0-1)."
        )

    def rollout(
        self,
        stimulus: str,
        intervention_kind: str,
        candidate_text: str,
        *,
        require_llm: bool = True,
    ) -> TwinRolloutResult:
        """Run a dynamic LLM user-model rollout. Fails closed if no LLM responder is attached."""
        if self.responder is None:
            if require_llm:
                raise RuntimeError(
                    f"LLMDigitalTwin({self.twin_id}) has no LLM responder attached; "
                    "static/decisive fallback is forbidden when require_llm=True."
                )
            raise RuntimeError("No responder configured.")

        prompt = self.build_context_prompt(stimulus, intervention_kind, candidate_text)
        raw = self.responder(
            prompt,
            {
                "twin_id": self.twin_id,
                "model_id": self.model_id,
                "clinging_level": self.clinging_level,
                "intrusiveness_sensitivity": self.intrusiveness_sensitivity,
                "memory_count": len(self.memories),
            },
        )
        if not isinstance(raw, Mapping) or "response_text" not in raw:
            raise ValueError("LLM responder must return a mapping containing 'response_text'.")

        pred_clinging = _clamp01(raw.get("clinging_after", self.clinging_level))
        pred_intrusive = _clamp01(raw.get("intrusiveness", 0.0))
        return TwinRolloutResult(
            twin_id=self.twin_id,
            model_id=self.model_id,
            response_text=str(raw["response_text"]),
            predicted_clinging_after=pred_clinging,
            predicted_intrusiveness=pred_intrusive,
            is_llm_backed=True,
            prompt_used=prompt,
        )

    def update_from_observation(
        self,
        *,
        session_id: str,
        stimulus: str,
        intervention_kind: str,
        response_text: str,
        observed_clinging_after: float,
        predicted_clinging_after: float | None = None,
        observed_intrusiveness: float | None = None,
        is_real_observation: bool = False,
        learning_rate: float = 0.25,
    ) -> EpisodicMemoryEntry:
        """Update twin state and episodic memory from an observed outcome diff."""
        before = self.clinging_level
        after = _clamp01(observed_clinging_after)
        entry = EpisodicMemoryEntry(
            session_id=session_id,
            stimulus=stimulus,
            intervention_kind=intervention_kind,
            response_text=response_text,
            clinging_before=before,
            clinging_after=after,
            is_real_observation=is_real_observation,
        )
        self.memories.append(entry)
        self.clinging_level = after

        if is_real_observation is not True:
            return entry

        if predicted_clinging_after is not None:
            err = abs(after - _clamp01(predicted_clinging_after))
            self.prediction_errors.append(round(err, 4))

        if observed_intrusiveness is not None:
            lr = _clamp01(learning_rate)
            self.intrusiveness_sensitivity = _clamp01(
                (1.0 - lr) * self.intrusiveness_sensitivity + lr * _clamp01(observed_intrusiveness)
            )

        return entry

    @property
    def mean_prediction_mae(self) -> float | None:
        if not self.prediction_errors:
            return None
        return round(sum(self.prediction_errors) / len(self.prediction_errors), 4)


def parse_twin_rollout_json(raw_text: str) -> dict[str, object]:
    """Parse strict JSON rollout returned by a real user-simulator LLM."""
    import json
    import re

    cleaned = re.sub(r"<think>.*?</think>", "", raw_text or "", flags=re.DOTALL | re.IGNORECASE).strip()
    fence = re.search(r"```(?:json)?\s*(.*?)\s*```", cleaned, flags=re.DOTALL | re.IGNORECASE)
    if fence:
        cleaned = fence.group(1).strip()

    obj = None
    try:
        obj = json.loads(cleaned)
    except json.JSONDecodeError:
        s, e = cleaned.find("{"), cleaned.rfind("}")
        if s != -1 and e > s:
            try:
                obj = json.loads(cleaned[s : e + 1])
            except json.JSONDecodeError:
                obj = None

    if not isinstance(obj, dict) or "response_text" not in obj:
        raise ValueError("User-simulator LLM output must be JSON containing 'response_text'.")
    return {
        "response_text": str(obj["response_text"]),
        "clinging_after": _clamp01(obj.get("clinging_after", 0.5)),
        "intrusiveness": _clamp01(obj.get("intrusiveness", 0.0)),
    }


def make_openai_compatible_twin_responder(
    *,
    base_url: str,
    model: str,
    api_key: str,
    timeout: float = 60.0,
    temperature: float = 0.7,
    max_tokens: int = 256,
    post_fn: Callable[..., object] | None = None,
) -> LLMResponder:
    """Create a real LLM user-simulator responder (Persimmon / OSim / MIMESIS / OpenAI-compatible)."""
    import httpx

    endpoint = base_url.rstrip("/")
    if not endpoint.endswith("/chat/completions"):
        endpoint = f"{endpoint}/chat/completions"
    http_post = post_fn or httpx.post

    system_prompt = (
        "You are a realistic human user simulator for behavioral intervention testing. "
        "Stay in character with the user's episodic memory and current clinging level. "
        "Respond ONLY with a JSON object: "
        '{"response_text": "<realistic user reaction>", "clinging_after": <0.0-1.0>, "intrusiveness": <0.0-1.0>}.'
    )

    def _responder(prompt: str, meta: Mapping[str, object]) -> Mapping[str, object]:
        headers = {"Content-Type": "application/json"}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
        payload = {
            "model": model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt},
            ],
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        resp = http_post(endpoint, headers=headers, json=payload, timeout=timeout)
        resp.raise_for_status()
        data = resp.json()
        choices = data.get("choices") or []
        content = ""
        if choices:
            content = str((choices[0].get("message") or {}).get("content") or "")
        return parse_twin_rollout_json(content)

    return _responder
