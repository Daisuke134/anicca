"""Measure single-thread CPU latency of MIT Silero VAD ONNX for R-08."""

from __future__ import annotations

import argparse
import json
import math
import platform
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from models.manager.voice.silero_vad_bargein import (
    SILERO_VAD_ONNX_SHA256,
    SileroVadBargeInDetector,
    verify_sha256,
)


def _pct(sorted_vals: list[float], p: float) -> float:
    idx = max(0, min(len(sorted_vals) - 1, math.ceil((p / 100.0) * len(sorted_vals)) - 1))
    return round(sorted_vals[idx], 4)


def run_benchmark(model_path: Path, *, chunks: int = 500, warmup: int = 20) -> dict:
    sha = verify_sha256(model_path, SILERO_VAD_ONNX_SHA256)
    detector = SileroVadBargeInDetector(model_path, sample_rate=16000)
    silence = np.zeros(512, dtype=np.float32)

    for _ in range(warmup):
        detector.process_chunk(silence)

    latencies_ms: list[float] = []
    last_prob = 0.0
    for _ in range(chunks):
        t0 = time.perf_counter()
        res = detector.process_chunk(silence)
        latencies_ms.append((time.perf_counter() - t0) * 1000.0)
        last_prob = res.speech_prob

    latencies_ms.sort()
    p95 = _pct(latencies_ms, 95.0)
    return {
        "benchmark_type": "cpu_latency_microbenchmark",
        "scope_note": "Measures ONNX CPU inference latency and silence false-positive rate only; does not claim human speech WER or live barge-in accuracy.",
        "measured_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "model": "snakers4/silero-vad",
        "license": "MIT",
        "weights_sha256": sha,
        "sample_rate_hz": 16000,
        "chunk_samples": 512,
        "chunk_duration_ms": 32.0,
        "chunks_measured": chunks,
        "threads": 1,
        "platform": platform.platform(),
        "latency_p50_ms": _pct(latencies_ms, 50.0),
        "latency_p95_ms": p95,
        "latency_max_ms": round(latencies_ms[-1], 4),
        "silence_speech_prob": last_prob,
        "r08_slo_budget_ms": 2000.0,
        "p95_share_of_r08_slo_pct": round((p95 / 2000.0) * 100.0, 4),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--chunks", type=int, default=500)
    args = parser.parse_args()

    receipt = run_benchmark(args.model, chunks=args.chunks)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(receipt, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
