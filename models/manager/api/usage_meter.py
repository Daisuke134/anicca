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

import fcntl
import hashlib
import json
import os
import time
from pathlib import Path

EVENT_NAME = "manager_api_requests"


def _lock(stream, mode: int) -> None:
    deadline = time.monotonic() + 1.0
    while True:
        try:
            fcntl.flock(stream, mode | fcntl.LOCK_NB)
            return
        except BlockingIOError:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError("Usage ledger busy") from None
            time.sleep(min(0.01, remaining))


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
    data = (json.dumps(event, sort_keys=True) + "\n").encode("utf-8")
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    # Cooperating POSIX workers, one local filesystem. Do not append after
    # a torn record or silently repair data from a different request.
    with path.open("a+b", buffering=0) as f:
        _lock(f, fcntl.LOCK_EX)
        fd = f.fileno()
        start = os.fstat(fd).st_size
        if start and os.pread(fd, 1, start - 1) != b"\n":
            raise OSError("Incomplete usage ledger; reconcile before resuming")
        try:
            remaining = memoryview(data)
            while remaining:
                written = f.write(remaining)
                if not written:
                    raise OSError("Short usage ledger write")
                remaining = remaining[written:]
            os.fsync(fd)
            parent = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
            try:
                os.fsync(parent)
            finally:
                os.close(parent)
        except OSError:
            os.ftruncate(fd, start)
            os.fsync(fd)
            raise
    return event


def summarize(path: Path, *, customer: str) -> dict:
    out = {"object": "usage", "customer": customer, "requests": 0, "prompt_tokens": 0,
           "completion_tokens": 0, "total_tokens": 0, "by_model": {}}
    path = Path(path)
    try:
        reader = path.open("rb")
    except FileNotFoundError:
        return out
    with reader:
        _lock(reader, fcntl.LOCK_SH)
        raw = reader.read()
    if raw and not raw.endswith(b"\n"):
        raise OSError("Incomplete usage ledger; reconcile before resuming")
    for line in raw.decode("utf-8").splitlines():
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
