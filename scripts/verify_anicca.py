"""Executable pstack verification runner for Anicca (principle-prove-it-works).

Runs real deterministic verification suites across Anicca subsystems, captures
exact exit codes and durations, and explicitly marks host-unavailable checks
(such as iOS Simulator on Linux) as 'inconclusive' instead of guessing.
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
import time
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class CheckResult:
    name: str
    status: str  # "pass" | "fail" | "inconclusive"
    duration_sec: float
    command: str
    detail: str


def _run_cmd(name: str, cmd: list[str], *, env: dict[str, str] | None = None) -> CheckResult:
    t0 = time.perf_counter()
    proc = subprocess.run(
        cmd,
        cwd=REPO_ROOT,
        env=env,
        capture_output=True,
        text=True,
    )
    dur = round(time.perf_counter() - t0, 3)
    combined = (proc.stdout + "\n" + proc.stderr).strip().splitlines()
    tail = combined[-1] if combined else ""
    return CheckResult(
        name=name,
        status="pass" if proc.returncode == 0 else "fail",
        duration_sec=dur,
        command=" ".join(cmd),
        detail=tail[:200],
    )


def run_all_checks(*, include_web: bool = True) -> dict:
    py = sys.executable
    env = dict(os.environ)
    env["PYTHONPATH"] = str(REPO_ROOT)

    results: list[CheckResult] = [
        _run_cmd(
            "promptfoo_evals",
            [py, "-m", "unittest", "discover", "-s", "evals/promptfoo", "-p", "test_*.py"],
            env=env,
        ),
        _run_cmd(
            "promptfoo_tests",
            [py, "-m", "unittest", "discover", "-s", "evals/promptfoo/tests", "-p", "test_*.py"],
            env=env,
        ),
        _run_cmd(
            "manager_api_tests",
            [py, "-m", "unittest", "discover", "-s", "models/manager/api/tests", "-p", "test_*.py"],
            env=env,
        ),
        _run_cmd(
            "manager_release_tests",
            [py, "-m", "unittest", "discover", "-s", "models/manager/release/tests", "-p", "test_*.py"],
            env=env,
        ),
        _run_cmd(
            "manager_ontology_tests",
            [py, "-m", "unittest", "discover", "-s", "models/manager/ontology/tests", "-p", "test_*.py"],
            env=env,
        ),
    ]

    if include_web:
        node = shutil.which("node")
        if node:
            test_files = sorted(
                str(p.relative_to(REPO_ROOT))
                for p in list((REPO_ROOT / "apps/landing/marketing/tests").glob("*.test.mjs"))
                + list((REPO_ROOT / "apps/landing/marketing/scripts").glob("*.test.mjs"))
            )
            if test_files:
                results.append(_run_cmd("landing_managerbench_web", [node, "--test", *test_files], env=env))
            else:
                results.append(
                    CheckResult("landing_managerbench_web", "inconclusive", 0.0, "node --test", "no test files found")
                )
        else:
            results.append(
                CheckResult("landing_managerbench_web", "inconclusive", 0.0, "node --test", "node not installed")
            )

    if platform.system() != "Darwin":
        results.append(
            CheckResult(
                name="ios_gate07_simulator",
                status="inconclusive",
                duration_sec=0.0,
                command="xcodebuild / maestro (macOS only)",
                detail=f"host is {platform.system()}; run on macOS runner or Mac mini",
            )
        )

    passed = sum(1 for r in results if r.status == "pass")
    failed = sum(1 for r in results if r.status == "fail")
    inconclusive = sum(1 for r in results if r.status == "inconclusive")

    return {
        "schema_version": 1,
        "framework": "pstack/verify-anicca",
        "verified_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "host": platform.platform(),
        "summary": {
            "pass": passed,
            "fail": failed,
            "inconclusive": inconclusive,
            "all_runnable_passed": failed == 0,
        },
        "checks": [asdict(r) for r in results],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Run Anicca pstack verification suite.")
    parser.add_argument("--json", action="store_true", help="Emit JSON verification receipt.")
    parser.add_argument("--skip-web", action="store_true", help="Skip Node landing/ManagerBench tests.")
    args = parser.parse_args()

    receipt = run_all_checks(include_web=not args.skip_web)
    if args.json:
        print(json.dumps(receipt, indent=2, ensure_ascii=False))
    else:
        for c in receipt["checks"]:
            print(f"[{c['status'].upper():12s}] {c['name']} ({c['duration_sec']}s) — {c['detail']}")
        s = receipt["summary"]
        print(f"Summary: pass={s['pass']} fail={s['fail']} inconclusive={s['inconclusive']}")
    return 0 if receipt["summary"]["all_runnable_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
