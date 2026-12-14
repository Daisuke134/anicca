"""Contract test: oss-gguf-benchmark.yml must expose all runner suite choices (R-07)."""

from pathlib import Path
import re

REPO_ROOT = Path(__file__).resolve().parents[4]
WORKFLOW_PATH = REPO_ROOT / ".github" / "workflows" / "oss-gguf-benchmark.yml"
RUNNER_PATH = REPO_ROOT / "models" / "manager" / "eval" / "oss_gguf_runner.py"


def test_workflow_exposes_real_hillstrom_500_suite():
    wf_text = WORKFLOW_PATH.read_text(encoding="utf-8")
    runner_text = RUNNER_PATH.read_text(encoding="utf-8")

    assert "'real_hillstrom_500'" in runner_text
    match = re.search(r"options:\s*\[([^\]]*real_hillstrom_500[^\]]*)\]", wf_text)
    assert match is not None, (
        "oss-gguf-benchmark.yml inputs.suite.options must include real_hillstrom_500"
    )
    options = [opt.strip() for opt in match.group(1).split(",")]
    for expected in ("smoke", "full", "l1_50", "real_hillstrom_500", "clinging_v1", "clinging_v2", "clinging_v3"):
        assert expected in options, f"Missing suite option: {expected}"
