"""Collect only bounded diagnostics and explicitly named intro screenshots."""
import json
from pathlib import Path
import shutil
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "apps/mobile/anicca-ios/scripts"))
from six_intro import HEADINGS, flow, gate


def render(root):
    """Reuse the pinned Apple Account alert handler before the first assertion."""
    alert = ''.join(gate('06-chat-reply.yaml',
        '7a8315a13da140af85234fe3f25763026fcdf388349242f90e0c794e63c9a026')[9:25])
    root.mkdir(parents=True, exist_ok=True)
    marker = "- extendedWaitUntil:"
    for lang in HEADINGS:
        text = flow(lang)
        if marker not in text:
            raise ValueError("Review localized startup flow")
        (root / f"{lang}.yaml").write_text(text.replace(marker, alert + marker, 1))


def collect(root, lang):
    """Recover only the expected screenshots and bounded failure metadata."""
    missing = []
    count = 0
    for stage in ("welcome", "entry", "compare", "reminder"):
        shots = list((root / lang).rglob(f"{lang}-{stage}.png"))
        if len(shots) == 1 and shots[0].is_file() and not shots[0].is_symlink() and shots[0].stat().st_size:
            shutil.copyfile(shots[0], root / "screens" / shots[0].name)
            count += 1
        else:
            missing.append(stage)

    result = {"screens": count, "missing": missing, "failed_command": None, "kind": "UNKNOWN"}
    allowed = {"assertConditionCommand", "tapOnElement", "launchAppCommand",
               "inputTextCommand", "runFlowCommand", "repeatCommand",
               "scrollUntilVisible", "waitForAnimationToEndCommand", "takeScreenshotCommand"}
    reports = list((root / lang).rglob("commands.json"))
    if len(reports) != 1:
        result["report"] = "ambiguous" if reports else "missing"
        return result

    result["report"] = "invalid"
    report = reports[0]
    if report.is_symlink() or not report.is_file():
        return result
    try:
        steps = json.loads(report.read_text())
        if not isinstance(steps, list) or not steps:
            return result
        statuses = [step["metadata"]["status"] for step in steps]
    except (OSError, ValueError, KeyError, TypeError):
        return result
    if not all(isinstance(status, str) and status for status in statuses):
        return result
    result["report"] = "readable"
    if "FAILED" in statuses:
        index = statuses.index("FAILED")
        result["failed_command"] = index + 1
        command = steps[index].get("command")
        if isinstance(command, dict) and len(command) == 1 and command.keys() <= allowed:
            result["kind"] = next(iter(command))
    return result


if __name__ == "__main__":
    if sys.argv[1] == "--render":
        render(Path(sys.argv[2]))
        sys.exit(0)
    root = Path(sys.argv[1])
    results = {lang: collect(root, lang) for lang in HEADINGS}
    (root / "screens/diagnostics.json").write_text(json.dumps(results, indent=2))
    for lang, row in results.items():
        phase = root / "screens" / f"{lang}.phase"
        if (row["screens"] != 4 or row["failed_command"] is not None
                or not phase.is_file() or phase.read_text().strip() != "complete"):
            sys.exit(1)
