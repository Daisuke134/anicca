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

import hashlib
import json
import threading
import time
from pathlib import Path
from typing import Iterable

EVENT_NAME = "manager_api_requests"
REFUND_EVENT_NAME = "manager_api_refunds"
_LOCK = threading.Lock()


def customer_id(authorization: str | None) -> str:
    if not authorization:
        return "anonymous"
    token = authorization.split(" ", 1)[1] if authorization.lower().startswith("bearer ") else authorization
    return "key_" + hashlib.sha256(token.strip().encode("utf-8")).hexdigest()[:16]


def _append_event(path: Path, event: dict) -> dict:
    path = Path(path)
    with _LOCK:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(event, sort_keys=True) + "\n")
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
    return _append_event(path, event)


def record_refund(path: Path, *, customer: str, request_id: str, reason: str) -> dict:
    """Append an idempotent refund adjustment for a previously metered request_id."""
    if not request_id or not str(request_id).strip():
        raise ValueError("request_id is required for refund")
    event = {
        "event_name": REFUND_EVENT_NAME,
        "identifier": f"refund:{request_id}",
        "timestamp": int(time.time()),
        "payload": {
            "customer": customer,
            "value": -1,
            "refunded_request_id": str(request_id),
            "reason": str(reason).strip() or "unspecified",
        },
    }
    return _append_event(path, event)


def _read_customer_ledger(path: Path, *, customer: str) -> tuple[dict[str, dict], set[str], int]:
    """Return (unique_requests_by_id, refunded_request_ids, duplicate_count)."""
    requests_by_id: dict[str, dict] = {}
    refunded_ids: set[str] = set()
    duplicates = 0
    path = Path(path)
    if not path.exists():
        return requests_by_id, refunded_ids, duplicates

    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        ev = json.loads(line)
        p = ev.get("payload", {})
        if p.get("customer") != customer:
            continue
        ev_name = ev.get("event_name", EVENT_NAME)
        if ev_name == REFUND_EVENT_NAME:
            rid = str(p.get("refunded_request_id", "")).strip()
            if rid:
                refunded_ids.add(rid)
            continue
        rid = str(ev.get("identifier", "")).strip()
        if rid and rid in requests_by_id:
            duplicates += 1
            continue
        key = rid or f"__anon_{len(requests_by_id)}"
        requests_by_id[key] = p
    return requests_by_id, refunded_ids, duplicates


def summarize(path: Path, *, customer: str) -> dict:
    requests_by_id, refunded_ids, duplicates = _read_customer_ledger(path, customer=customer)
    matched_refunds = {rid for rid in refunded_ids if rid in requests_by_id}
    out = {
        "object": "usage",
        "customer": customer,
        "requests": 0,
        "refunded_requests": len(matched_refunds),
        "billable_requests": 0,
        "duplicate_events_ignored": duplicates,
        "prompt_tokens": 0,
        "completion_tokens": 0,
        "total_tokens": 0,
        "by_model": {},
    }
    for p in requests_by_id.values():
        m = out["by_model"].setdefault(p.get("model", "?"), {"requests": 0, "total_tokens": 0})
        tokens = p.get("prompt_tokens", 0) + p.get("completion_tokens", 0)
        out["requests"] += 1
        out["prompt_tokens"] += p.get("prompt_tokens", 0)
        out["completion_tokens"] += p.get("completion_tokens", 0)
        out["total_tokens"] += tokens
        m["requests"] += 1
        m["total_tokens"] += tokens
    out["billable_requests"] = max(0, out["requests"] - out["refunded_requests"])
    return out


def reconcile_usage(path: Path, *, customer: str, billed_request_ids: Iterable[str]) -> dict:
    """Compare local ledger net billable request IDs against external billing/invoice IDs."""
    requests_by_id, refunded_ids, _ = _read_customer_ledger(path, customer=customer)
    all_metered = set(requests_by_id.keys())
    matched_refunds = refunded_ids & all_metered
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
