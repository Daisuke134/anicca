"""Step 2: Realtime Voice (Silero VAD ONNX) & YouTube Live Chat -> Live Manager API E2E bridge.

Connects:
1. Voice path: 16kHz PCM chunks -> MIT Silero VAD v5 ONNX (pinned SHA-256) ->
   barge-in / turn-end detection -> live Manager /v1/intervene -> /v1/decisions (<2s SLO).
2. YouTube Live path: YouTube Data API liveChatMessages.list payload ->
   existing youtube_live_chat_adapter.parse_list_response -> live Manager /v1/intervene ->
   /v1/decisions (<2s SLO, zero PII, shadow-mode default).
"""

from __future__ import annotations

import hashlib
import json
import time
import urllib.request
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import numpy as np

from models.manager.simulation.youtube_live_chat_adapter import parse_list_response

SILERO_VAD_ONNX_SHA256 = "f6f4407b41e05e277e7f5cfd9b9ae957b1dfe763c6076a934734c0b448e09b31"
USER_AGENT = (
    "Mozilla/5.0 (compatible; Google-Agent; "
    "+https://developers.google.com/crawling/docs/crawlers-fetchers/google-agent)"
)
LAUGH_TOKENS = ("草", "www", "笑", "😂", "🤣", "lol", "lmao")


@dataclass(frozen=True)
class RealtimeDecisionReceipt:
    surface: str
    case_id: str
    chosen_action: str
    assigned_probability: float
    treatment_assigned: bool
    e2e_latency_ms: float
    slo_under_2000ms: bool
    barge_in_interrupted: bool
    journal_status: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _post_json(url: str, payload: dict[str, Any], *, timeout: float = 5.0) -> dict[str, Any]:
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "User-Agent": USER_AGENT},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _verify_sha256(path: Path, expected: str) -> None:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    if h.hexdigest().lower() != expected.lower():
        raise ValueError(f"SHA-256 mismatch for {path}")


def _call_manager_and_log(
    *,
    manager_base_url: str,
    surface: str,
    case_id: str,
    history_hash: str,
    signal_magnitude: float,
    intervention_type: str,
    barge_in_interrupted: bool = False,
    backend: str = "prior",
    is_synthetic: bool = False,
    seed: int | None = None,
) -> RealtimeDecisionReceipt:
    t0 = time.perf_counter()
    intervene_payload = {
        "personal_history": {
            "recency": 1,
            "history": float(min(max(signal_magnitude, 1.0), 500.0)),
            "mens": 0,
            "womens": 0,
            "zip_code": "Urban",
            "newbie": 1,
            "channel": "Phone" if surface == "voice_stream" else "Web",
        },
        "candidates": [
            {"intervention_id": "no_send", "arm": "none"},
            {"intervention_id": f"{surface}_reply", "arm": "womens_email"},
        ],
        "backend": backend,
        "policy_mode": "stochastic",
        "seed": seed,
    }
    decision = _post_json(f"{manager_base_url.rstrip('/')}/v1/intervene", intervene_payload)
    latency_ms = round((time.perf_counter() - t0) * 1000.0, 3)

    chosen = str(decision["chosen_intervention_id"])
    assigned_p = float(decision["assigned_probability"])
    treated = bool(decision["treatment_assigned"])
    record_id = hashlib.sha256(case_id.encode("utf-8")).hexdigest()

    v2_record: dict[str, Any] = {
        "schema_version": "v2",
        "case_id": case_id,
        "surface": surface,
        "decision_point_at": time.time(),
        "available": True,
        "consent": {
            "simulation": True,
            "research_data": not is_synthetic,
            "consent_version": "realtime-v1",
        },
        "personal_history": {
            "persona_version": f"{surface}-v1",
            "history_hash": history_hash,
            "prior_turns_count": 0,
        },
        "treatment_assigned": treated,
        "policy_mode": "stochastic",
        "assigned_probability": assigned_p,
        "candidate_ids": list(decision["candidate_probabilities"].keys()),
        "candidate_probabilities": decision["candidate_probabilities"],
        "chosen_action_id": chosen,
        "intervention_type": intervention_type,
        "policy_version": "manager-realtime-v1",
        "backend": backend,
        "fallback": False,
        "is_synthetic": is_synthetic,
        "latency_ms": latency_ms,
        "barge_in_interrupted": barge_in_interrupted,
    }
    if treated:
        v2_record["delivery_id"] = f"rt-{case_id}"

    ingest_resp = _post_json(
        f"{manager_base_url.rstrip('/')}/v1/decisions",
        {"owner": f"{surface}-bridge", "record_id": record_id, "record": v2_record},
    )
    return RealtimeDecisionReceipt(
        surface=surface,
        case_id=case_id,
        chosen_action=chosen,
        assigned_probability=assigned_p,
        treatment_assigned=treated,
        e2e_latency_ms=latency_ms,
        slo_under_2000ms=latency_ms < 2000.0,
        barge_in_interrupted=barge_in_interrupted,
        journal_status=str(ingest_resp.get("status", "ok")),
    )


def run_voice_turn_with_silero_vad(
    pcm_chunks: list[np.ndarray],
    *,
    silero_model_path: Path,
    manager_base_url: str,
    turn_id: str,
    speech_threshold: float = 0.5,
    barge_in_frames: int = 3,
    backend: str = "prior",
    is_synthetic: bool = False,
    seed: int | None = None,
) -> tuple[RealtimeDecisionReceipt, dict[str, Any]]:
    """Run real Silero VAD ONNX over 16kHz 512-sample chunks, then call live Manager API."""
    _verify_sha256(silero_model_path, SILERO_VAD_ONNX_SHA256)
    import onnxruntime as ort

    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 1
    opts.inter_op_num_threads = 1
    sess = ort.InferenceSession(str(silero_model_path), sess_options=opts, providers=["CPUExecutionProvider"])

    state = np.zeros((2, 1, 128), dtype=np.float32)
    ctx = np.zeros((1, 64), dtype=np.float32)
    sr = np.array(16000, dtype=np.int64)

    t_vad_start = time.perf_counter()
    consec_speech = 0
    max_prob = 0.0
    barge_in = False
    for chunk in pcm_chunks:
        arr = np.asarray(chunk, dtype=np.float32).reshape(1, 512)
        window = np.concatenate([ctx, arr], axis=1)
        out, state = sess.run(None, {"input": window, "state": state, "sr": sr})
        ctx = window[:, -64:]
        prob = float(out[0][0])
        max_prob = max(max_prob, prob)
        if prob >= speech_threshold:
            consec_speech += 1
            if consec_speech >= barge_in_frames:
                barge_in = True
        else:
            consec_speech = 0
    vad_total_ms = round((time.perf_counter() - t_vad_start) * 1000.0, 3)

    case_id = f"voice-{turn_id}"
    history_hash = hashlib.sha256(f"{turn_id}:{len(pcm_chunks)}:{max_prob:.4f}".encode("utf-8")).hexdigest()[:24]
    receipt = _call_manager_and_log(
        manager_base_url=manager_base_url,
        surface="voice_stream",
        case_id=case_id,
        history_hash=history_hash,
        signal_magnitude=max_prob * 100.0 + len(pcm_chunks),
        intervention_type="reflection",
        barge_in_interrupted=barge_in,
        backend=backend,
        is_synthetic=is_synthetic,
        seed=seed,
    )
    vad_stats = {
        "chunks_processed": len(pcm_chunks),
        "vad_total_ms": vad_total_ms,
        "max_speech_prob": round(max_prob, 6),
        "barge_in_interrupted": barge_in,
    }
    return receipt, vad_stats


def process_youtube_live_chat_page(
    api_response: dict[str, Any],
    *,
    stream_start_epoch: float,
    manager_base_url: str,
    window_id: str,
    backend: str = "prior",
    is_synthetic: bool = False,
    seed: int | None = None,
) -> tuple[RealtimeDecisionReceipt, dict[str, Any]]:
    """Parse real YouTube Live Chat API page -> live Manager API -> zero-PII v2 journal."""
    page = parse_list_response(api_response, stream_start_epoch=stream_start_epoch)
    laugh_hits = sum(
        1 for m in page.messages if any(tok in m.text.lower() for tok in LAUGH_TOKENS)
    )
    case_id = f"ytlive-{window_id}"
    author_sig = ",".join(m.author_id for m in page.messages)
    history_hash = hashlib.sha256(f"{window_id}:{len(page.messages)}:{laugh_hits}:{author_sig}".encode("utf-8")).hexdigest()[:24]

    receipt = _call_manager_and_log(
        manager_base_url=manager_base_url,
        surface="youtube_live",
        case_id=case_id,
        history_hash=history_hash,
        signal_magnitude=float(len(page.messages) * 10 + laugh_hits * 25),
        intervention_type="humor",
        barge_in_interrupted=False,
        backend=backend,
        is_synthetic=is_synthetic,
        seed=seed,
    )
    window_stats = {
        "message_count": len(page.messages),
        "laugh_burst_count": laugh_hits,
        "poll_after_sec": page.poll_after_sec,
        "offline": page.offline,
    }
    return receipt, window_stats
