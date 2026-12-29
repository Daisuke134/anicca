"""R-18: per-request usage metering, refunds, and billing reconciliation for the Manager API.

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
from typing import Iterable

EVENT_NAME = "manager_api_requests"
REFUND_EVENT_NAME = "manager_api_refunds"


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


def _append_durable(path: Path, event: dict) -> dict:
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
    return _append_durable(path, event)


def record_refund(path: Path, *, customer: str, request_id: str, reason: str) -> dict:
    """Append a durable refund adjustment for a previously metered request_id."""
    if not isinstance(request_id, str) or not request_id.strip() or request_id != request_id.strip():
        raise ValueError("request_id is required for refund")
    event = {
        "event_name": REFUND_EVENT_NAME,
        "identifier": f"refund:{request_id}",
        "timestamp": int(time.time()),
        "payload": {
            "customer": customer,
            "value": -1,
            "refunded_request_id": request_id,
            "reason": str(reason).strip() or "unspecified",
        },
    }
    return _append_durable(path, event)


def _unique_fields(pairs):
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError("Duplicate usage field")
    return fields


def _event(line: str) -> tuple[str, str, dict]:
    """Validate a complete row before filtering by customer."""
    try:
        event = json.loads(line, object_pairs_hook=_unique_fields)
        identifier = event["identifier"]
        payload = event["payload"]
        ev_name = event["event_name"]
        if ev_name == REFUND_EVENT_NAME:
            rid = payload["refunded_request_id"]
            if (isinstance(identifier, str) and identifier and identifier == identifier.strip()
                    and isinstance(payload["customer"], str) and payload["customer"] == payload["customer"].strip()
                    and isinstance(rid, str) and rid and rid == rid.strip()
                    and type(event["timestamp"]) is int and event["timestamp"] >= 0
                    and payload["value"] == -1):
                return ev_name, identifier, payload
        strings = (identifier, payload["customer"])
        counts = (event["timestamp"], payload["latency_ms"], payload["value"],
                  payload["prompt_tokens"], payload["completion_tokens"])
        if (ev_name == EVENT_NAME
                and all(isinstance(s, str) and s and s == s.strip() for s in strings)
                and all(type(n) is int and n >= 0 for n in counts)
                and payload["value"] == 1
                and payload["model"] in ("manager-prior", "manager-v1")
                and (payload["model"] != "manager-prior"
                     or payload["prompt_tokens"] == payload["completion_tokens"] == 0)):
            return ev_name, identifier, payload
    except (KeyError, TypeError, RecursionError):
        pass
    raise ValueError("Invalid usage event")


def _read_validated_events(path: Path) -> tuple[dict[str, dict], dict[str, set[str]]]:
    """Read and validate all rows with shared flock; raise on torn or duplicate completions."""
    requests_by_id: dict[str, dict] = {}
    refunds_by_customer: dict[str, set[str]] = {}
    path = Path(path)
    try:
        reader = path.open("rb")
    except FileNotFoundError:
        return requests_by_id, refunds_by_customer
    with reader:
        _lock(reader, fcntl.LOCK_SH)
        raw = reader.read()
    if not raw:
        return requests_by_id, refunds_by_customer
    if not raw.endswith(b"\n"):
        raise OSError("Incomplete usage ledger; reconcile before resuming")
    seen_completions: set[str] = set()
    for line in raw[:-1].decode("utf-8").split("\n"):
        ev_name, identifier, p = _event(line)
        if ev_name == REFUND_EVENT_NAME:
            refunds_by_customer.setdefault(p["customer"], set()).add(p["refunded_request_id"])
            continue
        if identifier in seen_completions:
            raise ValueError("Duplicate completion in usage ledger")
        seen_completions.add(identifier)
        requests_by_id[identifier] = p
    return requests_by_id, refunds_by_customer


def summarize(path: Path, *, customer: str) -> dict:
    requests_by_id, refunds_by_customer = _read_validated_events(path)
    customer_ids = {rid for rid, p in requests_by_id.items() if p["customer"] == customer}
    matched_refunds = refunds_by_customer.get(customer, set()) & customer_ids
    out = {
        "object": "usage",
        "customer": customer,
        "requests": 0,
        "refunded_requests": len(matched_refunds),
        "billable_requests": 0,
        "prompt_tokens": 0,
        "completion_tokens": 0,
        "total_tokens": 0,
        "by_model": {},
    }
    for rid in customer_ids:
        p = requests_by_id[rid]
        m = out["by_model"].setdefault(p["model"], {"requests": 0, "total_tokens": 0})
        tokens = p["prompt_tokens"] + p["completion_tokens"]
        out["requests"] += 1
        out["prompt_tokens"] += p["prompt_tokens"]
        out["completion_tokens"] += p["completion_tokens"]
        out["total_tokens"] += tokens
        m["requests"] += 1
        m["total_tokens"] += tokens
    out["billable_requests"] = max(0, out["requests"] - out["refunded_requests"])
    return out


def reconcile_usage(path: Path, *, customer: str, billed_request_ids: Iterable[str]) -> dict:
    """Compare local ledger net billable request IDs against external billing/invoice IDs."""
    requests_by_id, refunds_by_customer = _read_validated_events(path)
    all_metered = {rid for rid, p in requests_by_id.items() if p["customer"] == customer}
    matched_refunds = refunds_by_customer.get(customer, set()) & all_metered
    expected_billable = all_metered - matched_refunds
    billed = {str(rid).strip() for rid in billed_request_ids if str(rid).strip()}

    missing_in_billing = sorted(expected_billable - billed)
    refunded_but_billed = sorted(matched_refunds & billed)
    unexpected_in_billing = sorted(billed - all_metered)

    return {
        "customer": customer,
        "reconciled": not (missing_in_billing or refunded_but_billed or unexpected_in_billing),
        "net_billable_requests": len(expected_billable),
        "billed_requests": len(billed),
        "missing_in_billing": missing_in_billing,
        "refunded_but_billed": refunded_but_billed,
        "unexpected_in_billing": unexpected_in_billing,
    }
