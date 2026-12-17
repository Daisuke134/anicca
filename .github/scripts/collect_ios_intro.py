"""Collect only bounded diagnostics and explicitly named intro screenshots."""
import json
from pathlib import Path
import shutil
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "apps/mobile/anicca-ios/scripts"))
from six_intro import HEADINGS


def collect(root, lang):
    """Recover only the expected screenshots and bounded failure metadata."""
    count = 0
    for stage in ("welcome", "entry", "compare", "reminder"):
        shots = list((root / lang).rglob(f"{lang}-{stage}.png"))
        if len(shots) == 1 and shots[0].is_file() and not shots[0].is_symlink() and shots[0].stat().st_size:
            shutil.copyfile(shots[0], root / "screens" / shots[0].name)
            count += 1

    result = {"screens": count, "failed_command": None, "kind": "UNKNOWN"}
    allowed = {"assertConditionCommand", "tapOnElement", "launchAppCommand",
               "inputTextCommand", "runFlowCommand", "repeatCommand",
               "scrollUntilVisible", "waitForAnimationToEndCommand", "takeScreenshotCommand"}
    try:
        report, = (root / lang).rglob("commands.json")
        for i, step in enumerate(json.loads(report.read_text()), 1):
            if step["metadata"]["status"] == "FAILED":
                result["failed_command"] = i
                kind, = step["command"]
                if kind in allowed:
                    result["kind"] = kind
                break
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return result


if __name__ == "__main__":
    root = Path(sys.argv[1])
    results = {lang: collect(root, lang) for lang in HEADINGS}
    (root / "screens/diagnostics.json").write_text(json.dumps(results, indent=2))
    for lang, row in results.items():
        phase = root / "screens" / f"{lang}.phase"
        if (row["screens"] != 4 or row["failed_command"] is not None
                or not phase.is_file() or phase.read_text().strip() != "complete"):
            sys.exit(1)
