"""R-11 LLM Judge Calibration Gate (`TPR >= 0.85`, `TNR >= 0.85`, `Pass/Fail >= 30`).

Enforces strict separation of real human labels (`is_synthetic=False`) vs synthetic data,
verifying per-failure-mode True Positive Rate, True Negative Rate, Cohen's kappa, and
minimum sample floors before allowing an LLM judge to be promoted for R-11 gating.
"""
from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Sequence

MIN_PASS_FLOOR = 30
MIN_FAIL_FLOOR = 30
MIN_TPR = 0.85
MIN_TNR = 0.85


@dataclass(frozen=True)
class JudgeCalibrationRecord:
    failure_mode: str
    human_failed: bool
    judge_failed: bool
    is_synthetic: bool = False


def evaluate_failure_mode_calibration(
    records: Iterable[JudgeCalibrationRecord],
    *,
    min_pass: int = MIN_PASS_FLOOR,
    min_fail: int = MIN_FAIL_FLOOR,
    min_tpr: float = MIN_TPR,
    min_tnr: float = MIN_TNR,
) -> dict[str, object]:
    rows = list(records)
    if any(r.is_synthetic for r in rows):
        raise ValueError("Synthetic records cannot be used for R-11 human judge calibration")

    by_mode: dict[str, list[JudgeCalibrationRecord]] = {}
    for r in rows:
        by_mode.setdefault(r.failure_mode, []).append(r)

    per_mode: dict[str, dict[str, object]] = {}
    all_passed = bool(by_mode)
    for mode, items in sorted(by_mode.items()):
        tp = sum(1 for x in items if x.human_failed and x.judge_failed)
        fn = sum(1 for x in items if x.human_failed and not x.judge_failed)
        tn = sum(1 for x in items if not x.human_failed and not x.judge_failed)
        fp = sum(1 for x in items if not x.human_failed and x.judge_failed)
        human_fail = tp + fn
        human_pass = tn + fp
        total = len(items)
        tpr = tp / human_fail if human_fail > 0 else 0.0
        tnr = tn / human_pass if human_pass > 0 else 0.0
        po = (tp + tn) / total if total > 0 else 0.0
        pe = (
            ((tp + fp) / total) * (human_fail / total)
            + ((tn + fn) / total) * (human_pass / total)
        ) if total > 0 else 0.0
        kappa = (po - pe) / (1.0 - pe) if pe < 1.0 else 0.0

        reasons: list[str] = []
        if human_pass < min_pass:
            reasons.append(f"human_pass_below_floor:{human_pass}<{min_pass}")
        if human_fail < min_fail:
            reasons.append(f"human_fail_below_floor:{human_fail}<{min_fail}")
        if tpr < min_tpr:
            reasons.append(f"tpr_below_threshold:{tpr:.4f}<{min_tpr}")
        if tnr < min_tnr:
            reasons.append(f"tnr_below_threshold:{tnr:.4f}<{min_tnr}")

        passed = len(reasons) == 0
        if not passed:
            all_passed = False
        per_mode[mode] = {
            "total": total,
            "human_pass": human_pass,
            "human_fail": human_fail,
            "tp": tp,
            "fn": fn,
            "tn": tn,
            "fp": fp,
            "tpr": round(tpr, 4),
            "tnr": round(tnr, 4),
            "cohens_kappa": round(kappa, 4),
            "passed": passed,
            "blockers": reasons,
        }

    return {
        "r11_judge_calibrated": all_passed,
        "thresholds": {
            "min_pass": min_pass,
            "min_fail": min_fail,
            "min_tpr": min_tpr,
            "min_tnr": min_tnr,
        },
        "failure_modes": per_mode,
    }


def load_calibration_jsonl(path: Path) -> list[JudgeCalibrationRecord]:
    records: list[JudgeCalibrationRecord] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        row = json.loads(line)
        records.append(
            JudgeCalibrationRecord(
                failure_mode=str(row["failure_mode"]),
                human_failed=bool(row["human_failed"]),
                judge_failed=bool(row["judge_failed"]),
                is_synthetic=bool(row.get("is_synthetic", False)),
            )
        )
    return records


def _main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check R-11 LLM judge calibration.")
    parser.add_argument("--jsonl", required=True)
    args = parser.parse_args(argv)
    report = evaluate_failure_mode_calibration(load_calibration_jsonl(Path(args.jsonl)))
    print(json.dumps(report, indent=2))
    return 0 if report["r11_judge_calibrated"] else 1


if __name__ == "__main__":
    raise SystemExit(_main())
