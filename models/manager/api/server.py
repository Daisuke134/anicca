"""Manager API — the minimal callable surface for Manager (2026-11-17).

Why this exists: the founder's standing order is that Manager must be
callable through an API and its outputs actually obtained and compared on
the same bench as GPT / Claude / Grok-class models. Before this file,
Manager existed as training code + weights on a VM disk, with no serving
surface at all.

What is served, honestly:
- backend "prior" (DEFAULT, this is what production serving is today):
  the population prior. Per-arm constant probabilities measured on the
  frozen Hillstrom test split (n=12,808): P(visit|womens_email)=0.1513,
  P(visit|no_email)=0.1062. No personalization, no text generation.
- backend "manager-v1": the actual post-trained weights
  (SmolLM2-135M-Instruct + LoRA merged, trained 2026-11-16 on 2,000
  Hillstrom SFT rows; branch codex/manager-v1-posttraining). Scores use
  the canonical v0 serialization (models/manager/v0/serialize.py):
  P(visit | history, arm) is read from the next-token distribution over
  {0, 1} at the digit position, exactly as eval_uplift.py does.
  Manager v1 FAILED its promotion gate (Qini 0.0026 vs random p95
  0.0715); it is served here as a candidate for measurement, NOT as the
  production default. See models/manager/v1/README.md.

Endpoints:
- GET  /health
- POST /v1/score     {personal_history, backend?} ->
                     {p_visit_treated, p_visit_control, uplift, backend}
- POST /v1/intervene {personal_history, candidates[], backend?, policy_mode?, seed?} ->
                     {chosen_intervention_id, scores, assigned_probability,
                      policy_mode, treatment_assigned, candidate_probabilities, backend}
- POST /v1/decisions {owner, record_id, record} -> Spec-1 v2 PII-firewalled ingest
- POST /v1/generate  {prompt, max_tokens?, backend?} -> {text, backend}
                     (manager-v1 only; prior is not a text generator and
                      says so with HTTP 400 instead of faking output)
- GET  /v1/models           OpenAI-compatible model list
- POST /v1/chat/completions OpenAI-compatible chat (R-18). Any OpenAI SDK
                     can call Manager by pointing base_url here:
                     * model "manager-prior": the last user message is a
                       JSON decision request {personal_history,
                       candidates, policy_mode?, seed?}; the reply content
                       is the /v1/intervene result as JSON.
                     * model "manager-v1": plain text generation.
                     Shapes follow the OpenAI Chat Completions object, the
                     same surface vLLM serves
                     (https://docs.vllm.ai/en/latest/serving/online_serving/openai_compatible_server/):
                     unknown model -> HTTP 404, stream=true -> HTTP 400
                     (not implemented, said plainly), errors in the
                     {"error": {...}} envelope.

Run:
  MANAGER_WEIGHTS_DIR=/path/to/out/manager-v1 \
  python -m uvicorn server:app --host 127.0.0.1 --port 8791
Weights are loaded lazily on the first manager-v1 request.
"""

import json
import math
import os
import random
import threading
import time
import uuid
from pathlib import Path

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from models.manager.api import usage_meter
from models.manager.api.v2_backend import (
    BackendUnavailableError,
    call_openai_compatible_chat,
    infer_v2_intervention,
    is_v2_backend_configured,
)
from models.manager.eval.selector import select_intervention
from models.manager.product.decision_records import ingest as ingest_decision_record

# --- Canonical serialization (copied from models/manager/v0/serialize.py,
# --- which is validated 2000/2000 against the shipped training file).
TREATED_TEXT = "send a promotional e-mail featuring women's products."
CONTROL_TEXT = "send no e-mail."
QUESTION = (
    "Will the person visit the website within two weeks? "
    "Answer 1 for yes, 0 for no.\nAnswer:"
)


def render_prompt(h: dict, treated: bool) -> str:
    iv = TREATED_TEXT if treated else CONTROL_TEXT
    return (
        f"History: recency={h['recency']}; spend={h['history']}; "
        f"mens={h['mens']}; womens={h['womens']}; zip={h['zip_code']}; "
        f"newbie={h['newbie']}; channel={h['channel']}.\n"
        f"Intervention: {iv}\n"
        f"{QUESTION}"
    )


# Population prior: per-arm visit rates on the frozen test split
# (models/manager/v0/data/cases_test.jsonl, n=12,808, measured 2026-11-17).
PRIOR_P_TREATED = 0.1513
PRIOR_P_CONTROL = 0.1062

WEIGHTS_DIR = os.environ.get(
    "MANAGER_WEIGHTS_DIR",
    os.path.expanduser(
        "~/workspace/anicca-wt-mgv1/models/manager/v1/out/manager-v1"
    ),
)

DEFAULT_DECISION_JOURNAL = os.path.expanduser("~/.anicca/manager_decisions.jsonl")

app = FastAPI(title="Manager API", version="0.2.0")

_model = None
_tokenizer = None
_load_lock = threading.Lock()


def _load_model():
    global _model, _tokenizer
    if _model is not None:
        return _model, _tokenizer
    with _load_lock:
        if _model is None:
            import torch
            from transformers import AutoModelForCausalLM, AutoTokenizer

            _tokenizer = AutoTokenizer.from_pretrained(WEIGHTS_DIR)
            _model = AutoModelForCausalLM.from_pretrained(
                WEIGHTS_DIR, torch_dtype=torch.float32
            )
            _model.eval()
    return _model, _tokenizer


def _v1_p_visit(h: dict, treated: bool) -> float:
    import torch

    model, tok = _load_model()
    prompt = render_prompt(h, treated) + " "
    ids = tok(prompt, return_tensors="pt")
    with torch.no_grad():
        logits = model(**ids).logits[0, -1]
    id0 = tok.encode("0", add_special_tokens=False)[0]
    id1 = tok.encode("1", add_special_tokens=False)[0]
    pair = torch.tensor([logits[id0].item(), logits[id1].item()])
    return torch.softmax(pair, dim=0)[1].item()


class HistoryIn(BaseModel):
    personal_history: dict
    backend: str = "prior"


class Candidate(BaseModel):
    intervention_id: str
    arm: str  # "womens_email" (treated) or "none" (control)


class InterveneIn(BaseModel):
    personal_history: dict
    candidates: list[Candidate]
    backend: str = "prior"
    policy_mode: str = "stochastic"
    seed: int | None = None


class DecisionIngestIn(BaseModel):
    owner: str
    record_id: str
    record: dict


class GenerateIn(BaseModel):
    prompt: str
    max_tokens: int = 48
    backend: str = "manager-v1"


@app.get("/health")
def health():
    return {
        "status": "ok",
        "default_backend": "prior",
        "backends": ["prior", "manager-v1", "anicca-v2"],
        "live_llm_configured": is_v2_backend_configured(),
        "weights_dir": WEIGHTS_DIR,
        "weights_present": os.path.exists(
            os.path.join(WEIGHTS_DIR, "model.safetensors")
        ),
        "note": "production serving is the prior; manager-v1 failed its "
        "promotion gate (Qini 0.0026 < random p95 0.0715) and is served "
        "for measurement only",
    }


@app.post("/v1/score")
def score(inp: HistoryIn):
    if inp.backend == "prior":
        p_t, p_c = PRIOR_P_TREATED, PRIOR_P_CONTROL
    elif inp.backend == "manager-v1":
        p_t = _v1_p_visit(inp.personal_history, True)
        p_c = _v1_p_visit(inp.personal_history, False)
    elif inp.backend == "anicca-v2":
        try:
            res = infer_v2_intervention(
                inp.personal_history,
                [
                    {"intervention_id": "treated", "arm": "send_message"},
                    {"intervention_id": "no_send", "arm": "none"},
                ],
            )
        except BackendUnavailableError as exc:
            raise HTTPException(503, str(exc)) from exc
        p_t = res.candidate_scores["treated"]
        p_c = res.candidate_scores["no_send"]
    else:
        raise HTTPException(400, f"unknown backend: {inp.backend}")
    return {
        "p_visit_treated": round(p_t, 6),
        "p_visit_control": round(p_c, 6),
        "uplift": round(p_t - p_c, 6),
        "backend": inp.backend,
    }


@app.post("/v1/intervene")
def intervene(inp: InterveneIn):
    return _intervene(inp)


def _intervene(inp: InterveneIn) -> dict:
    if not inp.candidates:
        raise HTTPException(400, "candidates must be non-empty")
    scores = []
    sim_predictions = {}
    candidate_ids = []
    v2_result = None
    if inp.backend == "anicca-v2":
        try:
            v2_result = infer_v2_intervention(
                inp.personal_history,
                [{"intervention_id": c.intervention_id, "arm": c.arm} for c in inp.candidates],
            )
        except BackendUnavailableError as exc:
            raise HTTPException(503, str(exc)) from exc

    for cand in inp.candidates:
        treated = cand.arm != "none"
        if inp.backend == "prior":
            p = PRIOR_P_TREATED if treated else PRIOR_P_CONTROL
        elif inp.backend == "manager-v1":
            p = _v1_p_visit(inp.personal_history, treated)
        elif inp.backend == "anicca-v2":
            assert v2_result is not None
            p = v2_result.candidate_scores[cand.intervention_id]
        else:
            raise HTTPException(400, f"unknown backend: {inp.backend}")
        scores.append({"intervention_id": cand.intervention_id, "p_visit": round(p, 6)})
        if not treated:
            sim_predictions["no_send"] = p
        else:
            sim_predictions[cand.intervention_id] = p
            candidate_ids.append(cand.intervention_id)

    if inp.policy_mode == "argmax" or not candidate_ids:
        best = max(scores, key=lambda s: s["p_visit"])
        out = {
            "chosen_intervention_id": best["intervention_id"],
            "scores": scores,
            "assigned_probability": 1.0,
            "policy_mode": "argmax",
            "treatment_assigned": best["intervention_id"] != "no_send",
            "candidate_probabilities": {best["intervention_id"]: 1.0},
            "backend": inp.backend,
        }
    else:
        if inp.policy_mode != "stochastic":
            raise HTTPException(400, f"unknown policy_mode: {inp.policy_mode}")
        rng = random.Random(inp.seed) if inp.seed is not None else None
        sel = select_intervention(sim_predictions, candidate_ids, rng=rng)
        out = {
            "chosen_intervention_id": sel["chosen_action_id"],
            "scores": scores,
            "assigned_probability": round(sel["assigned_probability"], 6),
            "policy_mode": sel["policy_mode"],
            "treatment_assigned": sel["treatment_assigned"],
            "candidate_probabilities": sel["candidate_probabilities"],
            "backend": inp.backend,
        }

    if v2_result is not None:
        chosen_is_pass = out["chosen_intervention_id"] == "no_send" or not out["treatment_assigned"]
        out["two_tool_action"] = "pass" if chosen_is_pass else "send_message"
        out["intervention_text"] = "" if chosen_is_pass else v2_result.intervention_text
        out["upstream_model"] = v2_result.upstream_model
        out["usage"] = {
            "prompt_tokens": v2_result.prompt_tokens,
            "completion_tokens": v2_result.completion_tokens,
        }
    return out


@app.post("/v1/decisions")
def ingest_decision(inp: DecisionIngestIn):
    journal_path = os.environ.get("MANAGER_DECISION_JOURNAL", DEFAULT_DECISION_JOURNAL)
    try:
        return ingest_decision_record(
            journal_path,
            inp.owner,
            {"record_id": inp.record_id, "record": inp.record},
        )
    except (ValueError, KeyError) as exc:
        raise HTTPException(400, str(exc)) from exc


@app.post("/v1/generate")
def generate(inp: GenerateIn):
    if inp.backend == "prior":
        raise HTTPException(
            400,
            "the prior is a constant scorer, not a text generator; "
            "use backend=manager-v1 for text",
        )
    if inp.backend == "anicca-v2":
        try:
            text, _, _, upstream = call_openai_compatible_chat(
                [{"role": "user", "content": inp.prompt}],
                max_tokens=inp.max_tokens,
            )
        except BackendUnavailableError as exc:
            raise HTTPException(503, str(exc)) from exc
        return {"text": text, "backend": inp.backend, "upstream_model": upstream}
    if inp.backend != "manager-v1":
        raise HTTPException(400, f"unknown backend: {inp.backend}")
    text, _, _ = _v1_generate(inp.prompt, inp.max_tokens)
    return {"text": text, "backend": inp.backend}


def _v1_generate(prompt: str, max_tokens: int) -> tuple[str, int, int]:
    """Generate with manager-v1. Returns (text, prompt_tokens, completion_tokens)."""
    import torch

    model, tok = _load_model()
    ids = tok(prompt, return_tensors="pt")
    with torch.no_grad():
        out = model.generate(
            **ids,
            max_new_tokens=max_tokens,
            do_sample=True,
            temperature=0.8,
            top_p=0.95,
            pad_token_id=tok.eos_token_id,
        )
    n_prompt = int(ids["input_ids"].shape[1])
    new_ids = out[0][n_prompt:]
    text = tok.decode(new_ids, skip_special_tokens=True)
    return text, n_prompt, int(new_ids.shape[0])


# --- OpenAI-compatible surface (R-18) ---------------------------------------

OPENAI_MODELS = {
    "manager-prior": "prior",
    "manager-v1": "manager-v1",
    "manager-v2": "anicca-v2",
}
_MODELS_CREATED = 1763337600  # 2026-11-17, the day this API first existed


class ChatMessage(BaseModel):
    role: str
    content: str | None = None


class ChatCompletionIn(BaseModel):
    model: str
    messages: list[ChatMessage]
    stream: bool = False
    max_tokens: int | None = None
    max_completion_tokens: int | None = None
    response_format: dict | None = None
    n: int = 1


def _openai_error(status: int, message: str, err_type: str, param: str | None = None):
    return JSONResponse(
        status_code=status,
        content={
            "error": {
                "message": message,
                "type": err_type,
                "param": param,
                "code": status,
            }
        },
    )


@app.get("/v1/models")
def list_models():
    return {
        "object": "list",
        "data": [
            {
                "id": model_id,
                "object": "model",
                "created": _MODELS_CREATED,
                "owned_by": "anicca",
            }
            for model_id in OPENAI_MODELS
        ],
    }


def _render_chat_prompt(messages: list[ChatMessage]) -> str:
    lines = [f"{m.role}: {m.content or ''}" for m in messages]
    lines.append("assistant:")
    return "\n".join(lines)


def _usage_log() -> Path | None:
    """Only the local research app permits optional metering."""
    log = os.environ.get("MANAGER_USAGE_LOG")
    return Path(log) if log else None


@app.get("/v1/usage")
def usage(
    authorization: str | None = Header(default=None),
    log: Path | None = Depends(_usage_log),
):
    if log is None:
        return _openai_error(404, "usage metering is off on this server", "NotFoundError")
    try:
        return usage_meter.summarize(log, customer=usage_meter.customer_id(authorization))
    except (OSError, ValueError):
        return _openai_error(503, "Usage ledger unavailable", "UsageUnavailable")


@app.post("/v1/chat/completions")
def chat_completions(
    inp: ChatCompletionIn,
    authorization: str | None = Header(default=None),
    log: Path | None = Depends(_usage_log),
):
    started = time.monotonic()
    if inp.model not in OPENAI_MODELS:
        return _openai_error(
            404,
            f"The model `{inp.model[:256]}` does not exist. "
            f"Available: {sorted(OPENAI_MODELS)}",
            "NotFoundError",
            "model",
        )
    if inp.stream:
        return _openai_error(
            400, "stream=true is not implemented by the Manager API", "BadRequestError", "stream"
        )
    if inp.n != 1:
        return _openai_error(400, "only n=1 is supported", "BadRequestError", "n")
    if not inp.messages:
        return _openai_error(400, "messages must be non-empty", "BadRequestError", "messages")

    backend = OPENAI_MODELS[inp.model]
    if backend == "prior":
        user_msgs = [m for m in inp.messages if m.role == "user"]
        if not user_msgs:
            return _openai_error(
                400, "manager-prior needs a user message", "BadRequestError", "messages"
            )
        try:
            request = json.loads(user_msgs[-1].content or "")
            decision_in = InterveneIn(**{**request, "backend": "prior"})
        except (json.JSONDecodeError, TypeError, ValueError) as exc:
            return _openai_error(
                400,
                "manager-prior is a decision model, not a text generator: the last "
                "user message must be JSON {personal_history, candidates, "
                f"policy_mode?, seed?}} ({type(exc).__name__})",
                "BadRequestError",
                "messages",
            )
        try:
            decision = _intervene(decision_in)
        except HTTPException as exc:
            return _openai_error(exc.status_code, str(exc.detail), "BadRequestError", "messages")
        content = json.dumps(decision, sort_keys=True)
        # The prior reads no tokens and writes none from a tokenizer, so it
        # reports zero usage rather than a made-up count.
        prompt_tokens, completion_tokens = 0, 0
        finish_reason = "stop"
    elif backend == "anicca-v2":
        max_new = inp.max_completion_tokens or inp.max_tokens or 256
        try:
            content, prompt_tokens, completion_tokens, _ = call_openai_compatible_chat(
                [{"role": m.role, "content": m.content or ""} for m in inp.messages],
                max_tokens=max_new,
                response_format=inp.response_format,
            )
        except BackendUnavailableError as exc:
            return _openai_error(503, str(exc), "ServiceUnavailableError")
        finish_reason = "length" if completion_tokens >= max_new else "stop"
    else:
        max_new = inp.max_completion_tokens or inp.max_tokens or 48
        content, prompt_tokens, completion_tokens = _v1_generate(
            _render_chat_prompt(inp.messages), max_new
        )
        finish_reason = "length" if completion_tokens >= max_new else "stop"

    completion_id = f"chatcmpl-{uuid.uuid4().hex}"
    if log is not None:
        try:
            usage_meter.record(
                log,
                customer=usage_meter.customer_id(authorization),
                model=inp.model,
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                request_id=completion_id,
                latency_ms=int((time.monotonic() - started) * 1000),
            )
        except OSError:
            return _openai_error(503, "Usage ledger unavailable", "UsageUnavailable")
    return {
        "id": completion_id,
        "object": "chat.completion",
        "created": int(time.time()),
        "model": inp.model,
        "choices": [
            {
                "index": 0,
                "message": {"role": "assistant", "content": content},
                "finish_reason": finish_reason,
                "logprobs": None,
            }
        ],
        "usage": {
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "total_tokens": prompt_tokens + completion_tokens,
        },
    }


def create_metered_app() -> FastAPI:
    """Run the isolated OpenAI-compatible surface with mandatory keyed usage."""
    import sqlite3
    from fastapi.concurrency import run_in_threadpool
    from models.manager.api.access import Access

    access = Access()
    metered = FastAPI(title="Manager metered API", openapi_url=None, redirect_slashes=False)

    # Resolve once alongside the quota database. In-flight completions must
    # never pick up a different ledger (or lose it) after admission.
    metered.dependency_overrides[_usage_log] = lambda: access.ledger_path

    @metered.get("/health")
    def readiness():
        return {"status": "ok"}

    metered.get("/v1/models")(list_models)
    metered.get("/v1/usage")(usage)
    metered.post("/v1/chat/completions")(chat_completions)

    @metered.middleware("http")
    async def admit(request, call_next):
        path = request.scope["path"].removeprefix(request.scope.get("root_path", ""))
        if path == "/health":
            return await call_next(request)
        digest = access.authorized(request.headers.getlist("authorization"))
        if digest is None:
            denied = _openai_error(401, "Missing or invalid API key", "AuthenticationError")
            denied.headers["WWW-Authenticate"] = "Bearer"
            return denied
        if os.getenv("MANAGER_USAGE_LOG") != access.ledger:
            return _openai_error(503, "Usage ledger configuration changed", "ServiceUnavailableError")
        if path == "/v1/chat/completions" and request.method == "POST":
            try:
                wait = await run_in_threadpool(access.retry_after, digest)
            except sqlite3.Error:
                return _openai_error(503, "Request quota unavailable", "ServiceUnavailableError")
            if wait:
                limited = _openai_error(429, "Request limit reached", "RateLimitError")
                limited.headers["Retry-After"] = str(wait)
                return limited
        return await call_next(request)

    return metered
