"""R-18: per-key usage metering for the Manager API.

One meter event per successful billable request, following Stripe's
usage-based billing practice
(https://docs.stripe.com/billing/subscriptions/usage-based/recording-usage-api):
customer id + numeric value + timestamp, a unique identifier per event so a
retried write is never counted twice, and aggregation per customer later.

The customer id is a salted-free SHA-256 prefix of the bearer key; the raw key
is never written. The ledger is an append-only JSONL file (MANAGER_USAGE_LEDGER)
or in-memory when no path is set. Nothing here sends usage anywhere or bills
anyone; ``meter_events()`` only prepares Stripe-shaped events.
"""
from __future__ import annotations

import hashlib
import json
import threading
import time
from collections import defaultdict
from pathlib import Path
from typing import Any


def customer_id_for(authorization: str | None) -> str:
    if not authorization or not authorization.strip():
        return "anonymous"
    token = authorization.strip()
    if token.lower().startswith("bearer "):
        token = token[7:].strip()
    if not token:
        return "anonymous"
    return "key_" + hashlib.sha256(token.encode("utf-8")).hexdigest()[:16]


class UsageLedger:
    def __init__(self, path: str | Path | None = None):
        self.path = Path(path) if path else None
        self._lock = threading.Lock()
        self._events: list[dict[str, Any]] = []
        self._ids: set[str] = set()
        if self.path and self.path.exists():
            for line in self.path.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    ev = json.loads(line)
                    if ev["identifier"] not in self._ids:
                        self._ids.add(ev["identifier"])
                        self._events.append(ev)

    def record(
        self,
        *,
        identifier: str,
        customer: str,
        model: str,
        prompt_tokens: int,
        completion_tokens: int,
        timestamp: int | None = None,
    ) -> bool:
        """Append one event; return False when the identifier was already recorded."""
        ev = {
            "identifier": identifier,
            "customer": customer,
            "model": model,
            "prompt_tokens": int(prompt_tokens),
            "completion_tokens": int(completion_tokens),
            "timestamp": int(timestamp if timestamp is not None else time.time()),
        }
        with self._lock:
            if identifier in self._ids:
                return False
            if self.path:
                self.path.parent.mkdir(parents=True, exist_ok=True)
                with self.path.open("a", encoding="utf-8") as f:
                    f.write(json.dumps(ev, sort_keys=True) + "\n")
            self._ids.add(identifier)
            self._events.append(ev)
        return True

    def summary(self, customer: str, since: int = 0) -> dict[str, Any]:
        rows: dict[str, dict[str, Any]] = defaultdict(
            lambda: {"requests": 0, "input_tokens": 0, "output_tokens": 0}
        )
        with self._lock:
            for ev in self._events:
                if ev["customer"] != customer or ev["timestamp"] < since:
                    continue
                r = rows[ev["model"]]
                r["requests"] += 1
                r["input_tokens"] += ev["prompt_tokens"]
                r["output_tokens"] += ev["completion_tokens"]
        return {
            "object": "list",
            "customer": customer,
            "since": since,
            "data": [{"object": "usage", "model": m, **v} for m, v in sorted(rows.items())],
        }

    def meter_events(self) -> list[dict[str, Any]]:
        """Stripe Meter Event shapes (event_name, payload, identifier, timestamp); not sent."""
        out: list[dict[str, Any]] = []
        with self._lock:
            for ev in self._events:
                tokens = ev["prompt_tokens"] + ev["completion_tokens"]
                for name, value, suffix in (
                    ("manager_api_requests", 1, "requests"),
                    ("manager_api_tokens", tokens, "tokens"),
                ):
                    out.append(
                        {
                            "event_name": name,
                            "identifier": f"{ev['identifier']}:{suffix}",
                            "timestamp": ev["timestamp"],
                            "payload": {"customer": ev["customer"], "model": ev["model"], "value": str(value)},
                        }
                    )
        return out
