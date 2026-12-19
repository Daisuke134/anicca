"""Modular regression verifier for Anicca (Promptfoo + R-20 + A-10 / R-16 / Menu suites).

Runs deterministic unittest suites that exist in the current checkout and explicitly
labels unmerged optional branch suites as `not_merged_yet` (never faking PASS).
Designed to run standalone or be imported by `scripts/verify_anicca.py`.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Sequence

REPO_ROOT = Path(__file__).resolve().parents[1]

REGRESSION_SUITES: tuple[tuple[str, str, bool], ...] = (
    ("promptfoo_5_pillars", "evals/promptfoo/test_promptfoo_evals.py", True),
    ("r20_release_gate", "models/manager/release/tests/test_release_gate.py", True),
    ("r14_youtube_live_pilot_guard", "models/manager/streams/tests/test_youtube_live_pilot_guard.py", True),
    ("a10_human_likeness_audit", "models/manager/eval/tests/test_human_likeness_audit.py", False),
    ("r16_real_prefix_rollout", "models/manager/simulation/tests/test_real_prefix_rollout_generator.py", False),
    ("r20_open_dashboard", "models/manager/release/tests/test_open_dashboard.py", False),
    ("menu1_oss5_colab", "models/manager/posttrain/tests/test_oss5_colab_remote.py", False),
    ("menu2_coro_rl", "models/manager/posttrain/tests/test_coro_rl.py", False),
    ("menu3_ontology_extractor", "models/manager/graph/tests/test_ontology_extractor.py", False),
    ("menu4_managerbench_v2_100", "benchmarks/managerbench/v2/tests/test_cases_v2.py", False),
    ("menu6_r11_judge_calibration", "models/manager/eval/tests/test_judge_calibration.py", False),
    ("rl_gym_env_and_audit", "models/manager/rl/tests/test_anicca_gym_env_and_audit.py", True),
    ("grpo_empirical_guards", "models/manager/rl/tests/test_grpo_guards.py", True),
    ("rl_distillation_and_parity", "models/manager/rl/tests/test_distillation_and_parity.py", True),
    ("a6_train_unsloth_dpo", "models/manager/posttrain/tests/test_a6_train_unsloth_dpo.py", True),
    ("p1_decision_id_binding", "models/manager/product/tests/test_decision_id_binding.py", True),
    ("p1_permitted_memory_ablation", "models/manager/product/tests/test_permitted_memory_ablation.py", True),
)


@dataclass(frozen=True)
class SuiteCheck:
    name: str
    path: str
    required: bool
    status: str  # "pass" | "fail" | "not_merged_yet"
    duration_sec: float
    detail: str


def run_regression_suites(root: Path = REGRESSION_SUITES and REPO_ROOT) -> dict[str, object]:
    results: list[SuiteCheck] = []
    for name, rel_path, required in REGRESSION_SUITES:
        target = root / rel_path
        if not target.exists():
            status = "fail" if required else "not_merged_yet"
            results.append(
                SuiteCheck(
                    name=name,
                    path=rel_path,
                    required=required,
                    status=status,
                    duration_sec=0.0,
                    detail="missing_required_suite" if required else "branch_not_merged_into_current_tree",
                )
            )
            continue

        t0 = time.perf_counter()
        proc = subprocess.run(
            [sys.executable, "-m", "unittest", str(target)],
            cwd=root,
            capture_output=True,
            text=True,
            env={**dict(__import__("os").environ), "PYTHONPATH": str(root)},
        )
        dt = round(time.perf_counter() - t0, 4)
        combined = (proc.stderr or proc.stdout).strip().splitlines()
        tail = combined[-1] if combined else ""
        results.append(
            SuiteCheck(
                name=name,
                path=rel_path,
                required=required,
                status="pass" if proc.returncode == 0 else "fail",
                duration_sec=dt,
                detail=tail,
            )
        )

    passed = sum(1 for r in results if r.status == "pass")
    failed = sum(1 for r in results if r.status == "fail")
    not_merged = sum(1 for r in results if r.status == "not_merged_yet")
    return {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "ok": failed == 0,
        "summary": {
            "total": len(results),
            "passed": passed,
            "failed": failed,
            "not_merged_yet": not_merged,
        },
        "checks": [asdict(r) for r in results],
    }


def _main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run Anicca deterministic regression gates.")
    parser.add_argument("--json", action="store_true", help="Print JSON output.")
    args = parser.parse_args(argv)
    report = run_regression_suites(REPO_ROOT)
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        s = report["summary"]
        print(f"verify_anicca_regression: ok={report['ok']} passed={s['passed']} failed={s['failed']} not_merged_yet={s['not_merged_yet']}")
        for c in report["checks"]:
            print(f"  - [{c['status']}] {c['name']} ({c['duration_sec']}s) {c['detail']}")
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(_main())
