"""Deterministic real-time latency, barge-in, and delivery audit for Anicca (R-08).

Enforces:
- Required logging fields on AniccaWorld + live voice path:
  model_version, candidates, selected_action, delivery_timestamp, mic_to_playback_ms.
- Strict separation of real vs synthetic records (is_synthetic=False required).
- Mic-to-playback p95 < 2000ms (2.0s) SLO.
- Explicit reporting of barge-in interruption, false speak, and missed cue rates.
"""

from __future__ import annotations

import argparse
import json
import math
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Iterable, Sequence

DEFAULT_P95_SLO_MS = 2000.0
REQUIRED_FIELDS = (
    "model_version",
    "candidates",
    "selected_action",
    "delivery_timestamp",
    "mic_to_playback_ms",
)


@dataclass(frozen=True)
class RealtimeAuditReport:
    total_records: int
    valid_real_records: int
    rejected_synthetic: int
    missing_required_fields: int
    p95_slo_ms: float
    mic_to_playback_p50_ms: float | None
    mic_to_playback_p95_ms: float | None
    mic_to_playback_max_ms: float | None
    barge_in_interruption_rate: float | None
    false_speak_rate: float | None
    missed_cue_rate: float | None
    surfaces: dict[str, int]
    passed: bool
    failure_reasons: list[str]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _percentile(sorted_values: Sequence[float], pct: float) -> float:
    """Compute nearest-rank percentile on a non-empty sorted sequence."""
    if not sorted_values:
        raise ValueError("Cannot compute percentile of empty sequence")
    if pct <= 0:
        return float(sorted_values[0])
    if pct >= 100:
        return float(sorted_values[-1])
    rank = math.ceil((pct / 100.0) * len(sorted_values))
    idx = max(0, min(len(sorted_values) - 1, rank - 1))
    return float(sorted_values[idx])


def _is_missing_required(record: dict[str, Any]) -> bool:
    for field in REQUIRED_FIELDS:
        if field not in record or record[field] is None:
            return True
    if not isinstance(record["model_version"], str) or not record["model_version"].strip():
        return True
    if not isinstance(record["candidates"], list) or len(record["candidates"]) == 0:
        return True
    if not isinstance(record["selected_action"], str) or not record["selected_action"].strip():
        return True
    if isinstance(record["delivery_timestamp"], str):
        if not record["delivery_timestamp"].strip():
            return True
    elif not isinstance(record["delivery_timestamp"], (int, float)):
        return True
    latency = record["mic_to_playback_ms"]
    if isinstance(latency, bool) or not isinstance(latency, (int, float)) or latency < 0:
        return True
    return False


def audit_realtime_records(
    records: Iterable[dict[str, Any]],
    *,
    p95_slo_ms: float = DEFAULT_P95_SLO_MS,
) -> RealtimeAuditReport:
    total_records = 0
    rejected_synthetic = 0
    missing_required_fields = 0
    latencies: list[float] = []
    barge_in_count = 0
    false_speak_count = 0
    missed_cue_count = 0
    surfaces: dict[str, int] = {}

    for rec in records:
        total_records += 1
        # Fail closed unless explicitly marked non-synthetic real data.
        if rec.get("is_synthetic") is not False:
            rejected_synthetic += 1
            continue
        if _is_missing_required(rec):
            missing_required_fields += 1
            continue

        latencies.append(float(rec["mic_to_playback_ms"]))
        if bool(rec.get("barge_in_interrupted", False)):
            barge_in_count += 1
        if bool(rec.get("false_speak", False)):
            false_speak_count += 1
        if bool(rec.get("missed_cue", False)):
            missed_cue_count += 1

        surface = str(rec.get("surface") or "unknown")
        surfaces[surface] = surfaces.get(surface, 0) + 1

    valid_real_records = len(latencies)
    failure_reasons: list[str] = []

    if valid_real_records == 0:
        failure_reasons.append("no_valid_real_records")
        p50 = p95 = max_ms = None
        barge_rate = false_rate = missed_rate = None
    else:
        sorted_lat = sorted(latencies)
        p50 = round(_percentile(sorted_lat, 50.0), 3)
        p95 = round(_percentile(sorted_lat, 95.0), 3)
        max_ms = round(sorted_lat[-1], 3)
        barge_rate = round(barge_in_count / valid_real_records, 4)
        false_rate = round(false_speak_count / valid_real_records, 4)
        missed_rate = round(missed_cue_count / valid_real_records, 4)
        if p95 >= p95_slo_ms:
            failure_reasons.append(f"p95_exceeds_slo:{p95}>={p95_slo_ms}")

    if missing_required_fields > 0:
        failure_reasons.append(f"missing_required_fields:{missing_required_fields}")

    passed = len(failure_reasons) == 0
    return RealtimeAuditReport(
        total_records=total_records,
        valid_real_records=valid_real_records,
        rejected_synthetic=rejected_synthetic,
        missing_required_fields=missing_required_fields,
        p95_slo_ms=p95_slo_ms,
        mic_to_playback_p50_ms=p50,
        mic_to_playback_p95_ms=p95,
        mic_to_playback_max_ms=max_ms,
        barge_in_interruption_rate=barge_rate,
        false_speak_rate=false_rate,
        missed_cue_rate=missed_rate,
        surfaces=surfaces,
        passed=passed,
        failure_reasons=failure_reasons,
    )


def _load_records(path: Path) -> list[dict[str, Any]]:
    raw = path.read_text(encoding="utf-8").strip()
    if not raw:
        return []
    if path.suffix == ".jsonl":
        return [json.loads(line) for line in raw.splitlines() if line.strip()]
    data = json.loads(raw)
    if isinstance(data, list):
        return data
    if isinstance(data, dict) and isinstance(data.get("records"), list):
        return data["records"]
    raise ValueError("Unsupported JSON structure: expected list or {'records': [...]}")


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Audit Anicca realtime latency & barge-in logs (R-08).")
    parser.add_argument("--input", required=True, type=Path, help="Path to JSON or JSONL telemetry file.")
    parser.add_argument("--output", type=Path, help="Optional path to write JSON audit report.")
    parser.add_argument("--p95-slo-ms", type=float, default=DEFAULT_P95_SLO_MS)
    args = parser.parse_args(argv)

    records = _load_records(args.input)
    report = audit_realtime_records(records, p95_slo_ms=args.p95_slo_ms)
    rendered = json.dumps(report.to_dict(), indent=2, ensure_ascii=False)
    if args.output:
        args.output.write_text(rendered + "\n", encoding="utf-8")
    else:
        print(rendered)
    return 0 if report.passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
