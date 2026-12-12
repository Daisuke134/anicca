#!/usr/bin/env python3
"""Fixed 25-slice ManagerBench PR smoke gate.

This gate is deliberately small and deterministic: it replays frozen public
receipts, checks 25 canonical family/task/condition slices against a versioned
manifest, and enforces run-level cost/latency budgets. It performs no model
inference, no network I/O, and no production-data access. The async full suite
remains the place for broad coverage and fresh inference.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import math
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
RUNNER_PATH = HERE / "run.py"
DEFAULT_MANIFEST = HERE / "smoke-manifest-v1.json"
ROW_FIELDS = ("family", "condition", "task", "arm")


class SmokeGateError(ValueError):
    """A smoke-gate invariant failed."""


def _strict_pairs(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise SmokeGateError(f"duplicate JSON object member: {key!r}")
        obj[key] = value
    return obj


def _reject_constant(value):
    raise SmokeGateError(f"invalid JSON numeric constant: {value}")


def load_json(path: Path):
    try:
        with path.open(encoding="utf-8") as fh:
            return json.load(fh, object_pairs_hook=_strict_pairs,
                             parse_constant=_reject_constant)
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise SmokeGateError(f"cannot decode {path}: {exc}") from exc


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _row_key(row) -> tuple[str, str, str, str]:
    return tuple(row[field] for field in ROW_FIELDS)


def _index_rows(rows, label: str):
    if not isinstance(rows, list) or not rows:
        raise SmokeGateError(f"{label}.rows must be a nonempty array")
    index = {}
    for row in rows:
        if not isinstance(row, dict):
            raise SmokeGateError(f"{label}.rows entries must be objects")
        key = _row_key(row)
        if key in index:
            raise SmokeGateError(f"duplicate {label} row identity: {key!r}")
        index[key] = row
    return index


def _is_number(value) -> bool:
    return type(value) in (int, float) and math.isfinite(value)


def _load_replay(root: Path):
    spec = importlib.util.spec_from_file_location("managerbench_replay", RUNNER_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.finite(module.aggregate(root))


def evaluate(current, manifest, *, elapsed_seconds: float, estimated_cost_usd: float,
             manifest_sha256: str | None = None):
    failures = []
    expected_metadata = {"artifact_type": "benchmark_receipt_replay",
                         "surface": "managerbench",
                         "aggregation_grain": "family_condition_task_model_arm"}
    if any(manifest.get(k) != v for k, v in expected_metadata.items()):
        failures.append("invalid ManagerBench receipt replay metadata")
    expected_rows = manifest.get("expected_rows")
    if not isinstance(expected_rows, list) or len(expected_rows) != 25:
        failures.append(f"manifest expected_rows count is {0 if expected_rows is None else len(expected_rows)}; required 25")
        expected_rows = []
    expected_index = _index_rows(expected_rows, "manifest.expected_rows")
    current_index = _index_rows(current.get("rows"), "current")

    budgets = manifest.get("budgets") or {}
    max_elapsed = budgets.get("max_elapsed_seconds")
    max_cost = budgets.get("max_estimated_cost_usd")
    if not _is_number(max_elapsed) or max_elapsed <= 0:
        failures.append("budgets.max_elapsed_seconds must be a positive number")
    elif elapsed_seconds > max_elapsed:
        failures.append(f"latency budget exceeded: {elapsed_seconds:.3f}s > {max_elapsed:.3f}s")
    if not _is_number(max_cost) or max_cost < 0:
        failures.append("budgets.max_estimated_cost_usd must be a nonnegative number")
    elif estimated_cost_usd > max_cost:
        failures.append(f"cost budget exceeded: ${estimated_cost_usd:.6f} > ${max_cost:.6f}")

    expected_sources = manifest.get("expected_sources_sha256") or {}
    current_sources = current.get("sources_sha256") or {}
    for source, expected_sha in sorted(expected_sources.items()):
        actual_sha = current_sources.get(source)
        if actual_sha != expected_sha:
            failures.append(f"source hash changed for {source}: {actual_sha} != {expected_sha}")

    measured = []
    for key, expected in expected_index.items():
        actual = current_index.get(key)
        label = "/".join(key)
        if actual is None:
            failures.append(f"missing smoke row: {label}")
            continue
        for field in ("n", "invalid_count", "abstention_rate", "source"):
            if actual.get(field) != expected.get(field):
                failures.append(f"{label}: {field} changed: {actual.get(field)!r} != {expected.get(field)!r}")
        expected_metrics = expected.get("metrics") or {}
        actual_metrics = actual.get("metrics") or {}
        if not expected_metrics:
            failures.append(f"{label}: manifest has no scalar metrics")
        for metric, rule in sorted(expected_metrics.items()):
            expected_value = rule.get("expected")
            direction = rule.get("direction")
            tolerance = rule.get("tolerance")
            actual_value = actual_metrics.get(metric)
            if not _is_number(expected_value) or not _is_number(tolerance) or tolerance < 0:
                failures.append(f"{label}.{metric}: invalid manifest scalar budget")
                continue
            if not _is_number(actual_value):
                failures.append(f"{label}.{metric}: actual value missing or nonnumeric")
                continue
            if direction == "lower_is_better":
                passed = actual_value <= expected_value + tolerance
            elif direction == "higher_is_better":
                passed = actual_value >= expected_value - tolerance
            else:
                failures.append(f"{label}.{metric}: invalid direction {direction!r}")
                continue
            measured.append({
                "row": label,
                "metric": metric,
                "expected": expected_value,
                "actual": actual_value,
                "direction": direction,
                "tolerance": tolerance,
                "passed": passed,
            })
            if not passed:
                failures.append(
                    f"{label}.{metric}: {actual_value!r} violates {direction} budget "
                    f"around expected {expected_value!r} ± {tolerance!r}"
                )

    return {
        "schema_version": 1,
        "gate": manifest.get("name"),
        **{field: manifest.get(field) for field in expected_metadata},
        "judge_version": manifest.get("judge_version"),
        "candidate_recorded_judge_version": manifest.get("candidate_recorded_judge_version"),
        "full_suite_mode": manifest.get("full_suite_mode"),
        "manifest_sha256": manifest_sha256,
        "passed": not failures,
        "failures": failures,
        "budgets": {
            "elapsed_seconds": {"actual": elapsed_seconds, "max": max_elapsed},
            "estimated_cost_usd": {"actual": estimated_cost_usd, "max": max_cost},
        },
        "rows_expected": len(expected_rows),
        "metrics_measured": len(measured),
        "measured": measured,
        "limitations": [
            "Frozen receipt replay only; no fresh inference, no production trace loop, no real user data.",
            "A pass blocks drift in the 25 fixed slices; it is not a new model-quality claim.",
            "This aggregate replay is not an intervention event or a society cohort result.",
        ],
    }


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--candidate", type=Path,
                        help="Optional precomputed replay JSON. Defaults to replaying the repo.")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--estimated-cost-usd", type=float, default=0.0,
                        help="Recorded measured/estimated spend for this gate run; default 0 for offline replay.")
    args = parser.parse_args(argv)

    started = time.perf_counter()
    manifest = load_json(args.manifest)
    manifest_sha = _sha256(args.manifest)
    current = load_json(args.candidate) if args.candidate else _load_replay(args.root)
    elapsed = time.perf_counter() - started
    report = evaluate(current, manifest, elapsed_seconds=elapsed,
                      estimated_cost_usd=args.estimated_cost_usd,
                      manifest_sha256=manifest_sha)
    payload = json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    if args.output:
        args.output.write_text(payload, encoding="utf-8")
    status = "PASS" if report["passed"] else "FAIL"
    print(f"{status}: {report['rows_expected']} fixed slices; {report['metrics_measured']} scalar metrics; "
          f"elapsed={elapsed:.3f}s; estimated_cost_usd={args.estimated_cost_usd:.6f}")
    if failures := report["failures"]:
        for failure in failures:
            print(f"FAIL: {failure}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
