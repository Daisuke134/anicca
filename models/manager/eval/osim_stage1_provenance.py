"""OSim-8B Stage 1 weight provenance, Psych-101 reproduction, and GPU quota guard (R-12).

Enforces:
- Strict separation between recovered original OSim-8B Stage 1 weights
  (provenance='original_stage1' with verified SHA-256) and retrained variants
  (provenance='retrained'). Retrained weights cannot certify Stage 1 recovery.
- Non-synthetic Psych-101 baseline reproduction within tolerance band.
- GPU budget and active-job inventory validation. For prelaunch conflict checks,
  supply the exact model/suite target as named by the inventory provider.
  This is a snapshot audit, not authentication or an atomic launch lock.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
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


def _finite(value: Any) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        result = float(value)
    except OverflowError:
        return None
    return result if math.isfinite(result) else None


def _target(item: Any) -> tuple[str, str] | None:
    if not isinstance(item, dict):
        return None
    model, suite = item.get("model"), item.get("suite")
    if not isinstance(model, str) or not model.strip() or not isinstance(suite, str) or not suite.strip():
        return None
    return model.strip().casefold(), suite.strip().casefold()


def audit_osim_stage1_provenance(
    record: dict[str, Any],
    *,
    expected_original_sha256: str,
    psych101_reference_score: float,
    psych101_tolerance: float = 0.02,
    min_compute_units: float = 10.0,
    launch_target: dict[str, str] | None = None,
    weights_path: Path | None = None,
) -> ProvenanceAuditReport:
    model_id = str(record.get("model_id") or "unknown").strip()
    provenance = str(record.get("provenance") or "unknown").strip()
    failure_reasons: list[str] = []

    if provenance not in VALID_PROVENANCES:
        failure_reasons.append(f"invalid_provenance:{provenance}")

    observed_sha = str(record.get("weights_sha256") or "").strip().lower()
    expected_sha = expected_original_sha256.strip().lower()
    valid_expected = re.fullmatch(r"[0-9a-f]{64}", expected_sha) is not None
    valid_observed = re.fullmatch(r"[0-9a-f]{64}", observed_sha) is not None
    if not valid_expected or not valid_observed:
        failure_reasons.append("invalid_sha256_format")
    matching_manifest = valid_expected and valid_observed and observed_sha == expected_sha
    sha256_verified = False
    if provenance == "original_stage1" and not matching_manifest:
        failure_reasons.append("original_stage1_sha256_mismatch")
    if provenance == "retrained" and matching_manifest:
        failure_reasons.append("retrained_labeled_with_original_hash")
    if weights_path is None:
        if provenance == "original_stage1":
            failure_reasons.append("original_weights_file_required")
    elif valid_observed:
        try:
            if not weights_path.is_file():
                raise OSError("not a regular file")
            actual_sha = compute_sha256(weights_path)
        except OSError:
            failure_reasons.append("unreadable_weights_file")
        else:
            sha256_verified = actual_sha == observed_sha
            if not sha256_verified:
                failure_reasons.append("weights_file_sha256_mismatch")
            if provenance == "retrained" and valid_expected and actual_sha == expected_sha:
                failure_reasons.append("retrained_bytes_match_original_hash")

    # Psych-101 baseline reproduction (must be non-synthetic with run_id)
    is_synth = record.get("is_synthetic")
    run_id = str(record.get("run_id") or "").strip()
    score = _finite(record.get("psych101_score"))
    ref = _finite(psych101_reference_score)
    tol = _finite(psych101_tolerance)
    psych101_reproduced = False
    if is_synth is not False:
        failure_reasons.append("synthetic_or_unverified_psych101_run")
    elif not run_id:
        failure_reasons.append("missing_run_id")
    elif score is None:
        failure_reasons.append("missing_psych101_score")
    elif ref is None or tol is None or tol < 0:
        failure_reasons.append("invalid_psych101_reference_or_tolerance")
    else:
        delta = abs(score - ref)
        if delta <= tol:
            psych101_reproduced = True
        else:
            failure_reasons.append(f"psych101_outside_tolerance:delta={delta:.4f}")

    # Compute budget & duplicate active job guard
    cu_raw = _finite(record.get("compute_units_remaining"))
    minimum = _finite(min_compute_units)
    if minimum is None or minimum < 0:
        failure_reasons.append("invalid_min_compute_units")
    compute_units = 0.0 if cu_raw is None or cu_raw < 0 else cu_raw
    if cu_raw is None or cu_raw < 0:
        failure_reasons.append("invalid_compute_units_remaining")
    elif minimum is not None and minimum >= 0 and compute_units < minimum:
        failure_reasons.append(f"insufficient_compute_units:{compute_units}<{minimum}")

    active_jobs = record.get("active_jobs")
    seen_targets: set[tuple[str, str]] = set()
    duplicate_active_jobs: list[str] = []
    planned = _target(launch_target)
    if launch_target is not None and planned is None:
        failure_reasons.append("invalid_launch_target")
    if not isinstance(active_jobs, list):
        failure_reasons.append("invalid_active_jobs_inventory")
    else:
        for i, job in enumerate(active_jobs):
            target = _target(job)
            job_id = job.get("job_id") if isinstance(job, dict) else None
            if target is None or not isinstance(job_id, str) or not job_id.strip():
                failure_reasons.append(f"invalid_active_job:{i}")
                continue
            if target == planned:
                failure_reasons.append(f"launch_target_already_active:{job_id}")
            if target in seen_targets:
                duplicate_active_jobs.append(job_id)
            seen_targets.add(target)
    if duplicate_active_jobs:
        failure_reasons.append(f"duplicate_active_jobs:{len(duplicate_active_jobs)}")

    is_original_stage1_certified = (
        provenance == "original_stage1"
        and matching_manifest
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
    parser.add_argument("--weights", type=Path, help="Authorized local weights file; required to certify the original")
    parser.add_argument("--launch-model", help="Exact model name in the active-job inventory")
    parser.add_argument("--launch-suite", help="Exact suite name in the active-job inventory")
    args = parser.parse_args(argv)
    if (args.launch_model is None) != (args.launch_suite is None):
        parser.error("provide both --launch-model and --launch-suite")
    target = None if args.launch_model is None else {"model": args.launch_model, "suite": args.launch_suite}

    record = json.loads(args.input.read_text(encoding="utf-8"))
    report = audit_osim_stage1_provenance(
        record,
        expected_original_sha256=args.expected_sha256,
        psych101_reference_score=args.psych101_ref,
        psych101_tolerance=args.tolerance,
        launch_target=target,
        weights_path=args.weights,
    )
    print(json.dumps(report.to_dict(), indent=2, ensure_ascii=False, allow_nan=False))
    return 0 if report.passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
