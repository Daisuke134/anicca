"""Contract tests for oss-gguf-benchmark.yml (R-07 suite + timeout guard from Run #48801206802)."""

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
    for expected in ("smoke", "full", "l1_50", "real_hillstrom_500", "clinging_v1", "clinging_v2"):
        assert expected in options, f"Missing suite option: {expected}"


def test_workflow_supports_single_winning_arm_and_timeout_guard():
    """Prevents Run #48801206802 90-minute timeout when running real_hillstrom_500 on CPU."""
    wf_text = WORKFLOW_PATH.read_text(encoding="utf-8")

    ablation_match = re.search(r"options:\s*\[([^\]]*thinking-off-grammar[^\]]*)\]", wf_text)
    assert ablation_match is not None, (
        "oss-gguf-benchmark.yml inputs.ablation.options must include single-arm thinking-off-grammar"
    )
    timeout_match = re.search(r"timeout-minutes:\s*(\d+)", wf_text)
    assert timeout_match is not None and int(timeout_match.group(1)) >= 180, (
        "oss-gguf-benchmark.yml timeout-minutes must be >= 180 for 500-case CPU suites"
    )
    assert "always()" in wf_text, (
        "oss-gguf-benchmark.yml artifact upload must use always() so completed arm receipts are preserved"
    )
