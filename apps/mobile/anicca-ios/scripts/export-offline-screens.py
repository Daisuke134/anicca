"""Copy the named screens out of an exported result bundle and say plainly what failed."""
import json
import re
import shutil
import sys
from pathlib import Path

NAMES = ("01-welcome", "02-consent", "10-chat", "20-daily-words", "21-daily-words-preview",
         "30-reflection", "31-reflection-history", "40-menu", "50-helplines")


def export(folder, out):
    manifest = folder / "manifest.json"
    tests = json.loads(manifest.read_text()) if manifest.is_file() else []
    found = {}
    for item in (item for test in tests for item in test.get("attachments", [])):
        name = re.fullmatch(r"(.+)_\d+_[\da-fA-F-]{36}\.png", item.get("suggestedHumanReadableName") or "")
        source = item.get("exportedFileName") or ""
        if name and name[1] in NAMES and Path(source).name == source and (folder / source).is_file():
            found[name[1]] = folder / source
    out.mkdir(parents=True, exist_ok=True)
    for name, source in found.items():
        shutil.copyfile(source, out / f"{name}.png")
    return [name for name in NAMES if name not in found]


def main(folder, out, summary, code):
    missing = export(Path(folder), Path(out))
    lang = Path(out).name
    try:
        report = json.loads(Path(summary).read_text())
    except (OSError, ValueError):
        report = {}
    passed = code == "0" and report.get("passedTests") == 1 and not report.get("failedTests")
    if passed and not missing:
        print(f"{lang}: all {len(NAMES)} screens captured")
        return 0
    reasons = [str(item.get("failureText", "")) for item in report.get("testFailures", [])] or [f"xcodebuild exit {code}, no test result"]
    text = " | ".join(reasons).replace("%", "%25").replace("\r", " ").replace("\n", " ")[:600]
    print(f"::error::Offline screens ({lang}): {text}; missing: {', '.join(missing) or 'none'}")
    return 1


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:5]))
