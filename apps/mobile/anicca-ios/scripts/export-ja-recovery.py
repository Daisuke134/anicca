"""Fail-closed partial recovery of genuine named 1.12.8 JA images and fixed-stage markers."""
import json
import re
import shutil
import struct
import sys
from pathlib import Path

NAMES = ("15-chat-landing", "17-reflection", "17b-practice-detail", "18-menu", "19-share", "20-interview")
OPTIONAL = ("01-welcome",)
STAGES = ("before-launch", "launched", "startup-ready", "startup-clear", "welcome-tapped",
          "consent-tapped", *("captured-" + name for name in (*OPTIONAL, *NAMES)))

def export(folder, out, names=NAMES):
    manifest = folder / "manifest.json"
    tests = json.loads(manifest.read_text()) if manifest.is_file() else []
    items = [item for test in tests for item in test.get("attachments", [])]
    found = {}
    phases = [st for st in STAGES if any(re.fullmatch(r"qa-stage-" + st + r"_[\d]+_[\da-fA-F-]{36}\.[a-zA-Z0-9]+", item.get("suggestedHumanReadableName") or "") for item in items)]
    for name in (*OPTIONAL, *names):
        matches = [item.get("exportedFileName") or "" for item in items
                   if re.fullmatch(name + r"_\d+_[\da-fA-F-]{36}\.png", item.get("suggestedHumanReadableName") or "")]
        if not matches: continue
        if len(matches) != 1 or Path(matches[0]).name != matches[0]: raise ValueError("Invalid named attachment")
        source = folder / matches[0]
        if source.is_symlink() or not source.is_file() or source in found.values(): raise ValueError("Invalid attachment")
        with source.open("rb") as stream: header = stream.read(24)
        if header != b"\x89PNG\r\n\x1a\n" + struct.pack(">I4sII", 13, b"IHDR", 1290, 2796):
            raise ValueError("Unexpected native screenshot dimensions")
        found[name] = source
    out.mkdir(parents=True, exist_ok=False)
    for name, source in found.items(): shutil.copyfile(source, out / (name + ".png"))
    return [name for name in names if name not in found], phases

def main(folder, out, summary, code, locale="ja"):
    if locale not in ("ja", "en"): return 2
    names = NAMES if locale == "ja" else ("15-chat-landing", "20-interview")
    try:
        missing, phases = export(Path(folder), Path(out), names)
    except (OSError, ValueError, TypeError, KeyError):
        print("::error::JA recovery export invalid.")
        return 1
    print("JA fixed stage markers: " + (", ".join(phases) or "none"))
    try:
        report = json.loads(Path(summary).read_text())
    except (OSError, ValueError):
        report = {}
    passed = code == "0" and report.get("passedTests") == 1 and not report.get("failedTests")
    if passed and not missing:
        print("Native screenshots captured and test passed")
        return 0
    print("::error::JA recovery test inconclusive or failed; missing: " + (", ".join(missing) or "none"))
    return 1

if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
