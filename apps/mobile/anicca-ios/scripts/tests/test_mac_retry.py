"""Run the workflow step offline. A stub records the GitHub request it would make."""

import json
import os
from pathlib import Path
import subprocess
import unittest

import yaml


WORKFLOW = Path(__file__).resolve().parents[5] / ".github/workflows/mac-retry.yml"
WAIT = {"conclusion": "cancelled", "steps": [], "labels": ["macos-15"], "runner_id": 0}
FAIL = {"conclusion": "failure", "steps": [{"conclusion": "failure"}], "labels": ["macos-15"]}
RETRY = "api -X POST runs/123/rerun-failed-jobs"


class MacRetryTests(unittest.TestCase):
    def replay(self, *jobs, total=None):
        step = yaml.safe_load(WORKFLOW.read_text())["jobs"]["again"]["steps"][0]["run"]
        step = step.replace("${{ github.event.workflow_run.run_attempt }}", "2")
        stub = r"""
        gh() {
          if [[ "$2" == "$RUN/attempts/2/jobs?per_page=100" && "$3" == "--jq" ]]; then
            jq -r "$4" <<<"$FIXTURE"
          else
            echo "$*" >&2
          fi
        }
        """
        data = {"jobs": jobs, "total_count": len(jobs) if total is None else total}
        result = subprocess.run(
            ["bash", "-eo", "pipefail", "-c", stub + step],
            env={"PATH": os.environ["PATH"], "RUN": "runs/123", "FIXTURE": json.dumps(data)},
            text=True, check=True, capture_output=True,
        )
        return result.stderr.strip()

    def test_mixed_walk_does_not_rerun_three_test_failures(self):
        # Run 52042615041 attempt 1. German, Portuguese and Spanish all reached the assertion.
        self.assertEqual(self.replay(FAIL, FAIL, FAIL, WAIT, {"conclusion": "success"}), "")

    def test_only_unassigned_macs_allow_one_retry(self):
        self.assertEqual(self.replay({"conclusion": "success"}, WAIT, {"conclusion": "skipped"}), RETRY)
        self.assertEqual(self.replay(WAIT, dict(WAIT, labels=["macos-15-intel"])), RETRY)
        self.assertEqual(self.replay({"conclusion": "success"}), "")

    def test_uncertain_or_assigned_jobs_are_left_alone(self):
        for change in ({"steps": [{}]}, {"runner_id": 123}, {"labels": ["ubuntu-latest"]},
                       {"conclusion": "timed_out"}, {"conclusion": None}):
            with self.subTest(change=change):
                self.assertEqual(self.replay(WAIT, dict(WAIT, **change)), "")
        self.assertEqual(self.replay(WAIT, total=2), "")


class MacShareTests(unittest.TestCase):
    """Five Macs run at a time for the whole account. One app change may ask for two, never one per language."""

    def test_an_app_change_asks_for_two_macs(self):
        macs = []
        for name in ("anicca-elder-walk.yml", "anicca-ios-build.yml"):
            jobs = yaml.safe_load((WORKFLOW.parent / name).read_text())["jobs"]
            for key, job in jobs.items():
                if job["runs-on"].startswith("macos") and key != "maestro":  # maestro starts only by hand
                    langs = job.get("strategy", {}).get("matrix", {}).get("langs")
                    macs += json.loads(langs.split("||")[1].split("'")[1]) if langs else [key]
        self.assertEqual(macs, ["ja,en", "unit-tests"])

    def test_no_mac_is_asked_for_before_the_cheap_tests_pass(self):
        jobs = yaml.safe_load((WORKFLOW.parent / "anicca-elder-walk.yml").read_text())["jobs"]
        self.assertEqual(jobs["walk"]["needs"], "checklist")
        self.assertEqual(jobs["checklist"]["runs-on"], "ubuntu-latest")
