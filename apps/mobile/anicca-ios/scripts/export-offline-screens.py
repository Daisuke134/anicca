"""Only named native screenshots; no raw test failure contents leave the runner."""
import json
import re
import shutil
import struct
import sys
from pathlib import Path

NAMES = ("00-start", "01-welcome", "02-breath", "10-drop", "03-worry", "72-heard", "04-path", "05-home", "06-noticed", "07-deed", "08-jar", "09-sit",
         "40-menu", "41-friend", "20-daily-words", "21-daily-words-preview", "42-write-review",
         "11-precepts", "12-first-drop", "13-hard", "13-help", "14-learned", "87-bell", "88-bell-first",
         "50-path", "51-ten", "52-month", "53-vessels", "86-stones", "87-stone", "88-passes", "89-week", "90-stroll", "91-bedtime", "94-day", "95-lastbreath", "96-heard", "98-long", "54-renew", "55-plans", "65-begun", "58-broken", "59-mend", "69-rest", "70-seven", "71-times", "75-told", "77-stand", "92-length", "93-open", "78-notice", "80-beat", "82-fit", "84-gong", "66-relief", "68-reliefskip", "76-told-source", "79-notice-end", "81-beat-end", "83-fit-end", "85-gong-end", "86-drift", "73-seven-share", "74-share-sheet", "67-relief-reply", "99-long-talk", "97-ten-days", "56-thirty-days", "57-compare",
         "64-island", "60-guest", "61-chou", "62-yoru", "63-arrows")

def export(folder, out, names):
    manifest = folder / "manifest.json"
    if not manifest.is_file(): return list(names)
    tests = json.loads(manifest.read_text())
    found = {}
    for name in names:
        matches = [item.get("exportedFileName") or "" for test in tests for item in test.get("attachments", [])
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
    for name, source in found.items(): shutil.copyfile(source, out / f"{name}.png")
    # Only a failed run has these: the last screen and its element tree, to see why it stopped.
    for test in tests:
        for item in test.get("attachments", []):
            name = re.match(r"failure-(screen|tree)_", item.get("suggestedHumanReadableName") or "")
            source = folder / Path(item.get("exportedFileName") or "").name
            if name and source.is_file() and not source.is_symlink():
                shutil.copyfile(source, out / f"failure-{name[1]}{'.png' if name[1] == 'screen' else '.txt'}")
    return [name for name in names if name not in found]

def main(folder, out, summary, code):
    lang = Path(out).name
    names = NAMES
    if lang in ("ko", "es", "fr", "de", "pt-BR"):
        names = tuple(n for n in NAMES if n not in ("98-long", "99-long-talk"))
    try:
        missing = export(Path(folder), Path(out), names)
        report = json.loads(Path(summary).read_text())
    except (OSError, ValueError, TypeError, KeyError):
        print(f"::error::Offline screens ({lang}): export or summary invalid.")
        return 1
    passed = code == "0" and report.get("passedTests") == 1 and not report.get("failedTests")
    if passed and not missing:
        print(f"{lang}: all {len(names)} native screens captured")
        return 0
    print(f"::error::Offline screens ({lang}): test did not pass or set incomplete; missing: {', '.join(missing) or 'none'}")
    return 1

if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:5]))
