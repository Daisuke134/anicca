"""Anicca v2 Behavioral Serializer & Live OpenAI-Compatible / LiteLLM Backend (Spec §17 / A-1).

Replaces Hillstrom `womens_email` / constant `PRIOR_P_TREATED = 0.1513` stubs with:
  1. Anicca v2 behavioral context serialization (`surface`, Ontology suffering/clinging state,
     `personal_graph`, `social_graph`, `candidates`) enforcing the explicit two-tool contract
     (`send_message` vs `pass`).
  2. Live inference over any OpenAI-compatible endpoint (LiteLLM Proxy, vLLM, Ollama,
     OpenRouter, Vercel AI Gateway) via stdlib HTTP (or optional `litellm` SDK).
  3. Loud failure (`BackendUnavailableError`) when unconfigured or unreachable — never
     silently falling back to constant Hillstrom priors.
"""

from __future__ import annotations

from dataclasses import dataclass
import json
import os
import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional, Sequence, Tuple


class BackendUnavailableError(RuntimeError):
    """Raised when the configured live LLM backend is missing or unreachable."""


@dataclass(frozen=True)
class V2InferenceResult:
    candidate_scores: Dict[str, float]
    two_tool_action: str  # "send_message" or "pass"
    intervention_text: str
    prompt_tokens: int
    completion_tokens: int
    upstream_model: str


def _clamp_prob(value: Any, default: float = 0.5) -> float:
    try:
        p = float(value)
    except (TypeError, ValueError):
        return default
    return max(0.01, min(0.99, p))


def serialize_anicca_v2_context(
    personal_history: Dict[str, Any],
    candidates: Sequence[Dict[str, Any]],
) -> List[Dict[str, str]]:
    """Serialize Anicca v2 behavioral state + candidates into OpenAI chat messages."""
    surface = personal_history.get("surface", "ios_chat")
    suffering_state = personal_history.get("suffering_state", "unknown")
    clinging_score = personal_history.get("clinging_score")
    personal_graph = personal_history.get("personal_graph", {})
    social_graph = personal_history.get("social_graph", {})
    recent_turns = personal_history.get("recent_turns", [])

    payload = {
        "schema": "anicca.manager.v2",
        "surface": surface,
        "suffering_state": suffering_state,
        "clinging_score": clinging_score,
        "personal_graph": personal_graph,
        "social_graph": social_graph,
        "recent_turns": recent_turns,
        "extra_context": {
            k: v
            for k, v in personal_history.items()
            if k
            not in {
                "surface",
                "suffering_state",
                "clinging_score",
                "personal_graph",
                "social_graph",
                "recent_turns",
            }
        },
        "candidates": list(candidates),
    }

    system_msg = (
        "You are Anicca Manager v2. Evaluate the behavioral context and candidate actions. "
        "Follow the strict two-tool contract: either choose `pass` (restraint, empty text) "
        "or `send_message` (brief, non-preachy intervention text). "
        "Return ONLY valid JSON with keys: "
        '{"scores": {"<intervention_id>": <float 0.01..0.99>, ...}, '
        '"two_tool_action": "send_message" | "pass", '
        '"intervention_text": "<string, must be empty when pass>"}.'
    )
    user_msg = json.dumps(payload, ensure_ascii=False, sort_keys=True)
    return [
        {"role": "system", "content": system_msg},
        {"role": "user", "content": user_msg},
    ]


def _get_live_config() -> Tuple[str, str, str, float]:
    base_url = os.environ.get("MANAGER_LLM_BASE_URL", "").strip().rstrip("/")
    model = os.environ.get("MANAGER_LLM_MODEL", "osim-8b").strip()
    api_key = os.environ.get("MANAGER_LLM_API_KEY", "").strip()
    timeout_s = float(os.environ.get("MANAGER_LLM_TIMEOUT_SECONDS", "15.0"))
    return base_url, model, api_key, timeout_s


def is_v2_backend_configured() -> bool:
    base_url, _, _, _ = _get_live_config()
    return bool(base_url)


def call_openai_compatible_chat(
    messages: Sequence[Dict[str, str]],
    *,
    max_tokens: int = 256,
    temperature: float = 0.2,
    response_format: Optional[Dict[str, Any]] = None,
) -> Tuple[str, int, int, str]:
    """Call live OpenAI-compatible / LiteLLM chat completions endpoint."""
    base_url, model, api_key, timeout_s = _get_live_config()
    if not base_url:
        raise BackendUnavailableError(
            "anicca-v2 backend requires MANAGER_LLM_BASE_URL (OpenAI-compatible / LiteLLM proxy)"
        )

    url = f"{base_url}/chat/completions"
    body: Dict[str, Any] = {
        "model": model,
        "messages": list(messages),
        "max_tokens": max_tokens,
        "temperature": temperature,
    }
    if response_format is not None:
        body["response_format"] = response_format

    headers = {
        "Content-Type": "application/json",
        "User-Agent": "Anicca-Manager-API/2.0",
    }
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    req = urllib.request.Request(
        url,
        data=json.dumps(body).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout_s) as resp:
            raw = resp.read().decode("utf-8")
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise BackendUnavailableError(f"Live LLM upstream request failed: {exc}") from exc

    try:
        data = json.loads(raw)
        content = data["choices"][0]["message"]["content"] or ""
        usage = data.get("usage") or {}
        prompt_tokens = int(usage.get("prompt_tokens", 0))
        completion_tokens = int(usage.get("completion_tokens", 0))
        upstream_model = str(data.get("model") or model)
    except (KeyError, IndexError, TypeError, ValueError) as exc:
        raise BackendUnavailableError(f"Malformed OpenAI-compatible response: {exc}") from exc

    return content, prompt_tokens, completion_tokens, upstream_model


def infer_v2_intervention(
    personal_history: Dict[str, Any],
    candidates: Sequence[Dict[str, Any]],
) -> V2InferenceResult:
    """Run live Anicca v2 inference for candidate scoring + two-tool decision."""
    messages = serialize_anicca_v2_context(personal_history, candidates)
    content, prompt_tokens, completion_tokens, upstream_model = call_openai_compatible_chat(
        messages,
        max_tokens=256,
        temperature=0.1,
        response_format={"type": "json_object"},
    )

    try:
        parsed = json.loads(content)
    except json.JSONDecodeError as exc:
        raise BackendUnavailableError(
            f"anicca-v2 upstream did not return valid JSON: {exc}"
        ) from exc

    raw_scores = parsed.get("scores")
    if not isinstance(raw_scores, dict):
        raise BackendUnavailableError("anicca-v2 JSON response missing `scores` object")

    candidate_scores: Dict[str, float] = {}
    for cand in candidates:
        cid = str(cand["intervention_id"])
        arm = str(cand.get("arm", ""))
        key = "no_send" if arm == "none" and "no_send" in raw_scores and cid not in raw_scores else cid
        candidate_scores[cid] = _clamp_prob(raw_scores.get(key, 0.5))

    action = str(parsed.get("two_tool_action") or "").strip()
    text = str(parsed.get("intervention_text") or "").strip()
    if action not in ("send_message", "pass"):
        best_cid = max(candidate_scores, key=lambda k: candidate_scores[k])
        is_control = any(
            str(c["intervention_id"]) == best_cid and str(c.get("arm", "")) == "none"
            for c in candidates
        )
        action = "pass" if is_control else "send_message"

    if action == "pass":
        text = ""

    return V2InferenceResult(
        candidate_scores=candidate_scores,
        two_tool_action=action,
        intervention_text=text,
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
        upstream_model=upstream_model,
    )
