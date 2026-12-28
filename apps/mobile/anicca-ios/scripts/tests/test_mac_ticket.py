"""Run the workflow step offline against a stubbed GitHub, with no waiting."""

import json
import os
from pathlib import Path
import subprocess
import tempfile
import time
import unittest

import yaml


WORKFLOW = Path(__file__).resolve().parents[5] / ".github/workflows/mac-ticket.yml"
STUB = r"""
sleep() { :; }
gh() {
  shift
  local url="" jqs="" post=""
  while [ $# -gt 0 ]; do
    case "$1" in
      -X) [ "$2" = POST ] && post=1; shift 2 ;;
      -f) shift 2 ;;
      --jq) jqs="$2"; shift 2 ;;
      *) url="$1"; shift ;;
    esac
  done
  if [ -n "$post" ]; then
    echo "${url##*/}" >> "$WORK/posts"
    [ "${url##*/}" = cancel ] && touch "$WORK/cancelled" || rm -f "$WORK/cancelled"
    return 0
  fi
  case "$url" in
    api/runs/7) if [ -e "$WORK/cancelled" ]; then echo completed; else echo "$RUN_STATE"; fi ;;
    api/runs/7/jobs*) jq -r "$jqs" <<<"$JOBS" ;;
    api/runs/8/jobs*) jq -r "$jqs" <<<"$OTHERS" ;;
    api/runs\?*) echo 8 ;;
    api/workflows/5/runs) if [ -e "$WORK/cancelled" ]; then echo "$NEWEST_AFTER"; else echo "$NEWEST"; fi ;;
    *) echo "unexpected $url" >&2; return 1 ;;
  esac
}
"""


def mac(status="queued", waited=600):
    at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() - waited))
    return {"id": 1, "status": status, "labels": ["macos-15"], "created_at": at}


class MacTicketTests(unittest.TestCase):
    def replay(self, *jobs, running=0, state="queued", newest="7", newest_after="7"):
        step = yaml.safe_load(WORKFLOW.read_text())["jobs"]["ask"]["steps"][0]["run"]
        with tempfile.TemporaryDirectory() as work:
            env = {"PATH": os.environ["PATH"], "WORK": work, "REPO": "api", "ID": "7", "WORKFLOW": "5", "BRANCH": "b",
                   "EVENT": "pull_request", "RUN_STATE": state, "NEWEST": newest, "NEWEST_AFTER": newest_after,
                   "JOBS": json.dumps({"jobs": jobs}), "OTHERS": json.dumps({"jobs": [mac("in_progress")] * running})}
            subprocess.run(["bash", "-eo", "pipefail", "-c", STUB + step], env=env, check=True, capture_output=True, text=True)
            posts = Path(work, "posts")
            return posts.read_text().split() if posts.exists() else []

    def test_a_request_left_behind_is_asked_again_a_limited_number_of_times(self):
        self.assertEqual(self.replay(mac()), ["cancel", "rerun-failed-jobs"] * 8)

    def test_it_leaves_everything_else_alone(self):
        for name, given in {
            "just asked": dict(jobs=[mac(waited=60)]),
            "a test is running": dict(jobs=[mac("in_progress")]),
            "one of two is running": dict(jobs=[mac(), mac("in_progress")]),
            "cheap tests come first": dict(jobs=[]),
            "all five places are taken": dict(jobs=[mac()], running=5),
            "already finished": dict(jobs=[mac()], state="completed"),
            "a newer commit exists": dict(jobs=[mac()], newest="9"),
        }.items():
            with self.subTest(name):
                self.assertEqual(self.replay(*given.pop("jobs"), **given), [])

    def test_a_commit_that_arrives_meanwhile_is_not_undone(self):
        self.assertEqual(self.replay(mac(), newest_after="9"), ["cancel"])


if __name__ == "__main__":
    unittest.main()
