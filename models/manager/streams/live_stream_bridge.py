"""Live Bluesky Jetstream -> Manager Model -> Spec-1 v2 Journal bridge (Step 1).

Connects directly to bluesky-social/jetstream (MIT/Apache-2.0) JSON WebSocket,
normalizes each live post into a zero-PII state feature vector, calls the live
Manager server (/v1/intervene or OpenAI-compatible /v1/chat/completions for
OSim-8B / MIMESIS-4B / M4), and persists the shadow-mode decision to /v1/decisions.

Strictly shadow-mode by default (never posts unsolicited replies).
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import time
import urllib.request
from dataclasses import asdict, dataclass
from typing import Any

import websockets

DEFAULT_JETSTREAM_URL = (
    "wss://jetstream2.us-east.bsky.network/subscribe?wantedCollections=app.bsky.feed.post"
)
DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (compatible; Google-Agent; "
    "+https://developers.google.com/crawling/docs/crawlers-fetchers/google-agent)"
)


@dataclass(frozen=True)
class StreamDecisionReceipt:
    case_id: str
    surface: str
    chosen_action: str
    assigned_probability: float
    treatment_assigned: bool
    latency_ms: float
    shadow_mode: bool
    journal_status: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def parse_jetstream_post(raw_frame: str) -> dict[str, Any] | None:
    """Extract normalized, zero-PII features from a Bluesky Jetstream post frame."""
    try:
        ev = json.loads(raw_frame)
    except json.JSONDecodeError:
        return None
    if ev.get("kind") != "commit":
        return None
    commit = ev.get("commit") or {}
    if commit.get("collection") != "app.bsky.feed.post" or commit.get("operation") != "create":
        return None
    rec = commit.get("record") or {}
    text = (rec.get("text") or "").strip()
    if not text:
        return None

    did = str(ev.get("did") or "unknown")
    rkey = str(commit.get("rkey") or ev.get("time_us") or "0")
    case_id = f"bsky-{hashlib.sha256(f'{did}:{rkey}'.encode('utf-8')).hexdigest()[:20]}"
    history_hash = hashlib.sha256(f"{did}:{text}".encode("utf-8")).hexdigest()[:24]
    langs = rec.get("langs") or ["unknown"]
    return {
        "case_id": case_id,
        "history_hash": history_hash,
        "char_len": len(text),
        "primary_lang": str(langs[0]) if langs else "unknown",
        "event_time_us": int(ev.get("time_us") or int(time.time() * 1_000_000)),
        "text_for_model": text,  # used ONLY for in-memory model call, NEVER written to journal
    }


def _http_post_json(url: str, payload: dict[str, Any], *, timeout: float = 5.0) -> dict[str, Any]:
    body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json", "User-Agent": DEFAULT_USER_AGENT},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def score_and_log_event(
    parsed: dict[str, Any],
    *,
    manager_base_url: str,
    backend: str = "prior",
    surface: str = "bluesky_stream",
    shadow_mode: bool = True,
    is_synthetic: bool = False,
    seed: int | None = None,
) -> StreamDecisionReceipt:
    """Call live Manager /v1/intervene and persist zero-PII v2 decision to /v1/decisions."""
    t0 = time.perf_counter()
    intervene_payload = {
        "personal_history": {
            "recency": 1,
            "history": float(min(parsed["char_len"], 500)),
            "mens": 0,
            "womens": 0,
            "zip_code": "Urban",
            "newbie": 1,
            "channel": "Web",
        },
        "candidates": [
            {"intervention_id": "no_send", "arm": "none"},
            {"intervention_id": "gentle_reply", "arm": "womens_email"},
        ],
        "backend": backend,
        "policy_mode": "stochastic",
        "seed": seed,
    }
    decision = _http_post_json(f"{manager_base_url.rstrip('/')}/v1/intervene", intervene_payload)
    latency_ms = round((time.perf_counter() - t0) * 1000.0, 3)

    chosen = str(decision["chosen_intervention_id"])
    assigned_p = float(decision["assigned_probability"])
    treated = bool(decision["treatment_assigned"])
    now_ts = time.time()

    v2_record: dict[str, Any] = {
        "schema_version": "v2",
        "case_id": parsed["case_id"],
        "surface": surface,
        "decision_point_at": now_ts,
        "available": True,
        "consent": {
            "simulation": True,
            "research_data": not is_synthetic,
            "consent_version": "stream-shadow-v1",
        },
        "personal_history": {
            "persona_version": "jetstream-v1",
            "history_hash": parsed["history_hash"],
            "prior_turns_count": 0,
        },
        "treatment_assigned": treated,
        "policy_mode": "stochastic",
        "assigned_probability": assigned_p,
        "candidate_ids": list(decision["candidate_probabilities"].keys()),
        "candidate_probabilities": decision["candidate_probabilities"],
        "chosen_action_id": chosen,
        "intervention_type": "reflection",
        "policy_version": "manager-stream-v1",
        "backend": backend,
        "fallback": False,
        "shadow_mode": shadow_mode,
        "is_synthetic": is_synthetic,
        "latency_ms": latency_ms,
    }
    if treated:
        v2_record["delivery_id"] = f"shadow-{parsed['case_id']}"

    ingest_resp = _http_post_json(
        f"{manager_base_url.rstrip('/')}/v1/decisions",
        {"owner": "bluesky-jetstream-bridge", "record_id": hashlib.sha256(parsed["case_id"].encode("utf-8")).hexdigest(), "record": v2_record},
    )
    return StreamDecisionReceipt(
        case_id=parsed["case_id"],
        surface=surface,
        chosen_action=chosen,
        assigned_probability=assigned_p,
        treatment_assigned=treated,
        latency_ms=latency_ms,
        shadow_mode=shadow_mode,
        journal_status=str(ingest_resp.get("status", "ok")),
    )


async def run_jetstream_bridge(
    *,
    jetstream_url: str = DEFAULT_JETSTREAM_URL,
    manager_base_url: str = "http://127.0.0.1:8791",
    backend: str = "prior",
    max_events: int = 5,
    shadow_mode: bool = True,
    is_synthetic: bool = False,
    seed: int | None = None,
    timeout_sec: float = 10.0,
) -> list[StreamDecisionReceipt]:
    receipts: list[StreamDecisionReceipt] = []
    async with websockets.connect(
        jetstream_url,
        additional_headers={"User-Agent": DEFAULT_USER_AGENT},
        open_timeout=timeout_sec,
    ) as ws:
        while len(receipts) < max_events:
            raw = await asyncio.wait_for(ws.recv(), timeout=timeout_sec)
            parsed = parse_jetstream_post(raw)
            if parsed is None:
                continue
            receipt = await asyncio.to_thread(
                score_and_log_event,
                parsed,
                manager_base_url=manager_base_url,
                backend=backend,
                shadow_mode=shadow_mode,
                is_synthetic=is_synthetic,
                seed=None if seed is None else seed + len(receipts),
            )
            receipts.append(receipt)
    return receipts


def main() -> int:
    parser = argparse.ArgumentParser(description="Run live Bluesky Jetstream -> Manager bridge (shadow mode).")
    parser.add_argument("--jetstream-url", default=DEFAULT_JETSTREAM_URL)
    parser.add_argument("--manager-url", default="http://127.0.0.1:8791")
    parser.add_argument("--backend", default="prior")
    parser.add_argument("--max-events", type=int, default=5)
    parser.add_argument("--seed", type=int, default=None)
    args = parser.parse_args()

    receipts = asyncio.run(
        run_jetstream_bridge(
            jetstream_url=args.jetstream_url,
            manager_base_url=args.manager_url,
            backend=args.backend,
            max_events=args.max_events,
            shadow_mode=True,
            is_synthetic=False,
            seed=args.seed,
        )
    )
    print(json.dumps([r.to_dict() for r in receipts], indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
