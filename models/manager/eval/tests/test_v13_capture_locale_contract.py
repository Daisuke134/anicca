"""Error-discovery regression test (Run #48786400039): v13 capture flow must work in EN & JA."""

from pathlib import Path
import re

REPO_ROOT = Path(__file__).resolve().parents[4]
CAPTURE_YAML = (
    REPO_ROOT
    / "apps"
    / "mobile"
    / "anicca-ios"
    / "maestro"
    / "v13-live-capture"
    / "capture.yaml"
)


def test_v13_capture_has_no_required_ja_only_text_selectors():
    """Required tapOn/extendedWaitUntil text selectors must match EN too (prevents Run #48786400039)."""
    lines = CAPTURE_YAML.read_text(encoding="utf-8").splitlines()
    jp_re = re.compile(r"[\u3040-\u30ff\u4e00-\u9fff]")
    offenders = []
    for lineno, line in enumerate(lines, start=1):
        stripped = line.strip()
        if stripped.startswith("#"):
            continue
        # Workflow sed-strips assertVisible lines when generating capture-en.yaml
        if "assertVisible" in stripped or "optional: true" in stripped:
            continue
        for match in re.finditer(r'text:\s*"([^"]+)"', stripped):
            selector = match.group(1)
            if jp_re.search(selector) and "|" not in selector:
                offenders.append((lineno, selector))
    assert not offenders, (
        f"Required Japanese-only text selector(s) break EN capture: {offenders}"
    )
