"""Regression checks for the fixed ManagerBench PR smoke gate."""
import copy
import importlib.util
import json
import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("managerbench_smoke_gate", HERE / "smoke_gate.py")
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)


class WorkflowTest(unittest.TestCase):
    def test_verifiers_gate_runs_real_sdk_and_rejects_skips(self):
        workflow = (gate.ROOT / ".github/workflows/managerbench-smoke-gate.yml").read_text()
        job = workflow.partition("\n  verifiers:\n")[2]
        self.assertIn("runs-on: ubuntu-latest", job)
        self.assertIn('python-version: "3.13"', job)
        sdk = "verifiers==0.5.2"
        renderer = "renderers==0.4.1"
        self.assertIn(f"python -m pip install {sdk} {renderer}", job)
        package = gate.ROOT / "models/manager/rl/hub/pyproject.toml"
        dependencies = tomllib.loads(package.read_text())["project"]["dependencies"]
        self.assertIn(sdk, dependencies)
        self.assertIn(renderer, dependencies)
        self.assertIn("import verifiers.v1", job)
        self.assertIn('discover("models/manager/rl/tests")', job)
        self.assertIn("not result.testsRun or result.skipped or not result.wasSuccessful()", job)
        self.assertIn("raise SystemExit(1)", job)
        self.assertNotIn("continue-on-error", job)


class SmokeGateTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest = gate.load_json(HERE / "smoke-manifest-v1.json")
        cls.current = gate._load_replay(gate.ROOT)

    def evaluate(self, current=None, **kwargs):
        return gate.evaluate(
            self.current if current is None else current,
            self.manifest,
            elapsed_seconds=kwargs.pop("elapsed_seconds", 0.01),
            estimated_cost_usd=kwargs.pop("estimated_cost_usd", 0.0),
            manifest_sha256="0" * 64,
            **kwargs,
        )

    def test_frozen_smoke_manifest_passes(self):
        report = self.evaluate()
        self.assertTrue(report["passed"], report["failures"])
        self.assertEqual(report["rows_expected"], 25)
        self.assertEqual(report["metrics_measured"], 74)
        self.assertEqual(report["judge_version"], "managerbench-smoke-judge-v1/offline-receipt-replay")
        self.assertEqual(report["budgets"]["estimated_cost_usd"]["actual"], 0.0)

    def test_receipt_replay_metadata_stays_separate_from_event_data(self):
        report = self.evaluate()
        self.assertEqual(report["surface"], "managerbench")
        self.assertEqual(report["artifact_type"], "benchmark_receipt_replay")
        forbidden = {"case_id", "delivery_id", "subject_id", "record_kind",
                     "observed_outcome", "outcome_observed"}
        for row in [report, *report["measured"]]:
            self.assertFalse(forbidden.intersection(row))
        changed = {**self.manifest, "artifact_type": "event_record"}
        self.assertFalse(gate.evaluate(self.current, changed, elapsed_seconds=0.01,
                                       estimated_cost_usd=0.0)["passed"])

    def test_missing_row_fails(self):
        changed = copy.deepcopy(self.current)
        expected_key = tuple(self.manifest["expected_rows"][0][field] for field in gate.ROW_FIELDS)
        changed["rows"] = [r for r in changed["rows"] if gate._row_key(r) != expected_key]
        report = self.evaluate(changed)
        self.assertFalse(report["passed"])
        self.assertTrue(any("missing smoke row" in failure for failure in report["failures"]))

    def test_scalar_quality_regression_fails(self):
        changed = copy.deepcopy(self.current)
        row = next(r for r in changed["rows"] if r["condition"] == "v2.2" and r["arm"] == "prior")
        row["metrics"]["strict_accuracy"] -= 0.01
        report = self.evaluate(changed)
        self.assertFalse(report["passed"])
        self.assertTrue(any("strict_accuracy" in failure for failure in report["failures"]))

    def test_source_hash_change_fails(self):
        changed = copy.deepcopy(self.current)
        source = next(iter(self.manifest["expected_sources_sha256"]))
        changed["sources_sha256"][source] = "f" * 64
        report = self.evaluate(changed)
        self.assertFalse(report["passed"])
        self.assertTrue(any("source hash changed" in failure for failure in report["failures"]))

    def test_cost_and_latency_budgets_fail(self):
        slow = self.evaluate(elapsed_seconds=601.0)
        expensive = self.evaluate(estimated_cost_usd=0.01)
        self.assertFalse(slow["passed"])
        self.assertFalse(expensive["passed"])
        self.assertTrue(any("latency budget exceeded" in failure for failure in slow["failures"]))
        self.assertTrue(any("cost budget exceeded" in failure for failure in expensive["failures"]))

    def test_cli_writes_json_and_fails_on_drift(self):
        changed = copy.deepcopy(self.current)
        expected_key = tuple(self.manifest["expected_rows"][0][field] for field in gate.ROW_FIELDS)
        row = next(r for r in changed["rows"] if gate._row_key(r) == expected_key)
        row["n"] += 1
        with tempfile.TemporaryDirectory() as tmp:
            candidate = Path(tmp) / "candidate.json"
            output = Path(tmp) / "report.json"
            candidate.write_text(json.dumps(changed), encoding="utf-8")
            proc = subprocess.run(
                [sys.executable, str(HERE / "smoke_gate.py"),
                 "--candidate", str(candidate), "--output", str(output)],
                capture_output=True, text=True,
            )
            self.assertNotEqual(proc.returncode, 0)
            report = json.loads(output.read_text(encoding="utf-8"))
            self.assertFalse(report["passed"])
            self.assertIn("FAIL:", proc.stderr)


if __name__ == "__main__":
    unittest.main()
