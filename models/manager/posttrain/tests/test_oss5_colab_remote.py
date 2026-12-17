"""Tests for OSS 5-model split Colab runner and remote eval job."""
from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
RUNNER = ROOT / "models/manager/posttrain/oss5_colab_remote.sh"
JOB = ROOT / "models/manager/posttrain/oss5_eval_job.py"


class TestOss5ColabRemote(unittest.TestCase):
    def test_bash_syntax_is_valid(self) -> None:
        res = subprocess.run(["bash", "-n", str(RUNNER)], capture_output=True, text=True)
        self.assertEqual(res.returncode, 0, res.stderr)

    def test_list_returns_all_five_models(self) -> None:
        res = subprocess.run(["bash", str(RUNNER), "list"], capture_output=True, text=True, check=True)
        for key in ("osim-8b", "mimesis-4b", "mimesis-9b", "userlm-8b", "halo-gemma-2b"):
            self.assertIn(key, res.stdout)

    def test_dry_run_outputs_valid_json_without_calling_colab(self) -> None:
        res = subprocess.run(
            ["bash", str(RUNNER), "--dry-run", "L4", "osim-8b"],
            capture_output=True,
            text=True,
            check=True,
        )
        payload = json.loads(res.stdout)
        self.assertEqual(payload["mode"], "dry_run")
        self.assertEqual(payload["model_key"], "osim-8b")
        self.assertEqual(payload["hf_repo"], "cmu-lti/osim-8b-mid")
        self.assertTrue(payload["auto_stop"])
        self.assertTrue(payload["detached"])

    def test_unknown_model_is_rejected(self) -> None:
        res = subprocess.run(
            ["bash", str(RUNNER), "--dry-run", "L4", "nonexistent-model"],
            capture_output=True,
            text=True,
        )
        self.assertEqual(res.returncode, 2)

    def test_eval_job_dry_run_cpu(self) -> None:
        res = subprocess.run(
            [sys.executable, str(JOB), "--model-key", "userlm-8b", "--dry-run"],
            capture_output=True,
            text=True,
            check=True,
        )
        payload = json.loads(res.stdout)
        self.assertEqual(payload["model_key"], "userlm-8b")
        self.assertEqual(payload["status"], "dry_run")
        self.assertIsNone(payload["real_score"])


if __name__ == "__main__":
    unittest.main()
