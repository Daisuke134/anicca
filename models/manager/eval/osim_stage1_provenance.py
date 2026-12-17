"""OSim-8B Stage 1 weight provenance, Psych-101 reproduction, and GPU quota guard (R-12).

Enforces:
- Strict separation between recovered original OSim-8B Stage 1 weights
  (provenance='original_stage1' with verified SHA-256) and retrained variants
  (provenance='retrained'). Retrained weights cannot certify Stage 1 recovery.
- Non-synthetic Psych-101 baseline reproduction within tolerance band.
- GPU / compute budget and active job deduplication before launching new jobs.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Sequence

VALID_PROVENANCES = frozenset({"original_stage1", "retrained"})


@dataclass(frozen=True)
class ProvenanceAuditReport:
    model_id: str
    provenance: str
    sha256_verified: bool
    psych101_reproduced: bool
    is_original_stage1_certified: bool
    compute_units_remaining: float
    duplicate_active_jobs: list[str]
    failure_reasons: list[str]
    passed: bool

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def compute_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def audit_osim_stage1_provenance(
    record: dict[str, Any],
    *,
    expected_original_sha256: str,
    psych101_reference_score: float,
    psych101_tolerance: float = 0.02,
    min_compute_units: float = 10.0,
) -> ProvenanceAuditReport:
    model_id = str(record.get("model_id") or "unknown").strip()
    provenance = str(record.get("provenance") or "unknown").strip()
    failure_reasons: list[str] = []

    if provenance not in VALID_PROVENANCES:
        failure_reasons.append(f"invalid_provenance:{provenance}")

    observed_sha = str(record.get("weights_sha256") or "").strip().lower()
    expected_sha = expected_original_sha256.strip().lower()
    sha256_verified = bool(observed_sha) and observed_sha == expected_sha

    if provenance == "original_stage1" and not sha256_verified:
        failure_reasons.append("original_stage1_sha256_mismatch")
    if provenance == "retrained" and sha256_verified:
        failure_reasons.append("retrained_labeled_with_original_hash")

    # Psych-101 baseline reproduction (must be non-synthetic with run_id)
    is_synth = record.get("is_synthetic")
    run_id = str(record.get("run_id") or "").strip()
    score = record.get("psych101_score")
    psych101_reproduced = False
    if is_synth is not False:
        failure_reasons.append("synthetic_or_unverified_psych101_run")
    elif not run_id:
        failure_reasons.append("missing_run_id")
    elif isinstance(score, bool) or not isinstance(score, (int, float)):
        failure_reasons.append("missing_psych101_score")
    else:
        delta = abs(float(score) - float(psych101_reference_score))
        if delta <= psych101_tolerance:
            psych101_reproduced = True
        else:
            failure_reasons.append(f"psych101_outside_tolerance:delta={delta:.4f}")

    # Compute budget & duplicate active job guard
    cu_raw = record.get("compute_units_remaining")
    if isinstance(cu_raw, bool) or not isinstance(cu_raw, (int, float)) or cu_raw < 0:
        compute_units = 0.0
        failure_reasons.append("invalid_compute_units_remaining")
    else:
        compute_units = float(cu_raw)
        if compute_units < min_compute_units:
            failure_reasons.append(f"insufficient_compute_units:{compute_units}<{min_compute_units}")

    active_jobs = record.get("active_jobs") or []
    seen_targets: set[str] = set()
    duplicate_active_jobs: list[str] = []
    for job in active_jobs:
        if not isinstance(job, dict):
            continue
        target = f"{job.get('model', '')}::{job.get('suite', '')}".strip().lower()
        if target in seen_targets:
            duplicate_active_jobs.append(str(job.get("job_id") or target))
        else:
            seen_targets.add(target)
    if duplicate_active_jobs:
        failure_reasons.append(f"duplicate_active_jobs:{len(duplicate_active_jobs)}")

    is_original_stage1_certified = (
        provenance == "original_stage1"
        and sha256_verified
        and psych101_reproduced
        and len(failure_reasons) == 0
    )

    return ProvenanceAuditReport(
        model_id=model_id,
        provenance=provenance,
        sha256_verified=sha256_verified,
        psych101_reproduced=psych101_reproduced,
        is_original_stage1_certified=is_original_stage1_certified,
        compute_units_remaining=compute_units,
        duplicate_active_jobs=duplicate_active_jobs,
        failure_reasons=failure_reasons,
        passed=len(failure_reasons) == 0,
    )


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Audit OSim-8B Stage 1 provenance & GPU quota (R-12).")
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--expected-sha256", required=True)
    parser.add_argument("--psych101-ref", required=True, type=float)
    parser.add_argument("--tolerance", type=float, default=0.02)
    args = parser.parse_args(argv)

    record = json.loads(args.input.read_text(encoding="utf-8"))
    report = audit_osim_stage1_provenance(
        record,
        expected_original_sha256=args.expected_sha256,
        psych101_reference_score=args.psych101_ref,
        psych101_tolerance=args.tolerance,
    )
    print(json.dumps(report.to_dict(), indent=2, ensure_ascii=False))
    return 0 if report.passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
