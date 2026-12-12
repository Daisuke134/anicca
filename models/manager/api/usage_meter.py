"""R-18: per-request usage metering for the Manager API (account-free part).

Every successful /v1/chat/completions call appends one meter event to a JSONL
ledger when MANAGER_USAGE_LOG is set. Events follow the shape of Stripe Billing
meter events (event_name, payload.stripe_customer_id-style customer, payload.value,
identifier for idempotency, timestamp) so they can be forwarded to a billing
meter later without reshaping (https://docs.stripe.com/billing/subscriptions/usage-based/recording-usage-api).
Forwarding them, hosting behind Vercel AI Gateway and pricing are account and
money decisions and are not done here.

The customer is a sha256 of the bearer key; the raw key is never written.
"""
from __future__ import annotations

import hashlib
import json
import threading
import time
from pathlib import Path

EVENT_NAME = "manager_api_requests"
_LOCK = threading.Lock()


def customer_id(authorization: str | None) -> str:
    if not authorization:
        return "anonymous"
    token = authorization.split(" ", 1)[1] if authorization.lower().startswith("bearer ") else authorization
    return "key_" + hashlib.sha256(token.strip().encode("utf-8")).hexdigest()[:16]


def record(path: Path, *, customer: str, model: str, prompt_tokens: int, completion_tokens: int,
           request_id: str, latency_ms: int) -> dict:
    event = {
        "event_name": EVENT_NAME,
        "identifier": request_id,
        "timestamp": int(time.time()),
        "payload": {
            "customer": customer,
            "value": 1,
            "model": model,
            "prompt_tokens": int(prompt_tokens),
            "completion_tokens": int(completion_tokens),
            "latency_ms": int(latency_ms),
        },
    }
    path = Path(path)
    with _LOCK:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(event, sort_keys=True) + "\n")
    return event


def summarize(path: Path, *, customer: str) -> dict:
    out = {"object": "usage", "customer": customer, "requests": 0, "prompt_tokens": 0,
           "completion_tokens": 0, "total_tokens": 0, "by_model": {}}
    path = Path(path)
    if not path.exists():
        return out
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        ev = json.loads(line)
        p = ev.get("payload", {})
        if p.get("customer") != customer:
            continue
        m = out["by_model"].setdefault(p.get("model", "?"), {"requests": 0, "total_tokens": 0})
        tokens = p.get("prompt_tokens", 0) + p.get("completion_tokens", 0)
        out["requests"] += 1
        out["prompt_tokens"] += p.get("prompt_tokens", 0)
        out["completion_tokens"] += p.get("completion_tokens", 0)
        out["total_tokens"] += tokens
        m["requests"] += 1
        m["total_tokens"] += tokens
    return out
