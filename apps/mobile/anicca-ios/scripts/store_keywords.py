#!/usr/bin/env python3
"""Check App Store keyword drafts against Apple's written rules. Reads files only.

Rules: https://developer.apple.com/app-store/search/ (100 characters, commas without
spaces, nothing already in the name or subtitle, no plurals, no competing app names).

Usage: python3 store_keywords.py KEYWORD_DIR INFO_DIR
"""
from pathlib import Path
import re
import sys

LIMIT = 100
COMPETITORS = {"calm", "headspace", "insight timer", "plum village", "waking up", "ai hotoke", "ぶっかつ"}
STRING = re.compile(r'"(\w+)"\s*=\s*"((?:\\.|[^"\\])*)";')
CJK = re.compile(r"[\u3040-\u30ff\u3400-\u9fff\u0e00-\u0e7f]")


def read_strings(path):
    return dict(STRING.findall(Path(path).read_text(encoding="utf-8")))


def _stem(word):
    return word[:-1] if len(word) > 3 and word.endswith("s") else word


def problems(keywords, name, subtitle):
    """Return [(code, detail)]; an empty list means the field follows the rules."""
    found = []
    if len(keywords) > LIMIT:
        found.append(("too_long", str(len(keywords))))
    if re.search(r",\s|\s,|,,|^,|,$|^\s|\s$", keywords):
        found.append(("spacing", keywords))
    listing = f"{name} {subtitle}".lower()
    listed = {_stem(w) for w in re.findall(r"\w+", listing)}
    seen = set()
    for term in (t.strip().lower() for t in keywords.split(",")):
        if not term:
            continue
        if _stem(term) in seen:
            found.append(("duplicate", term))
        seen.add(_stem(term))
        if term in COMPETITORS:
            found.append(("competitor", term))
        # Japanese, Chinese and Thai have no spaces, so look inside the listing text.
        if (term in listing) if CJK.search(term) else (_stem(term) in listed):
            found.append(("in_name", term))
    return found


def audit(keyword_dir, info_dir):
    rows = {}
    for path in sorted(Path(keyword_dir).glob("*.strings")):
        keywords = read_strings(path).get("keywords")
        if keywords is None:
            continue
        info = read_strings(Path(info_dir) / path.name)
        rows[path.stem] = {"length": len(keywords),
                           "problems": problems(keywords, info["name"], info["subtitle"])}
    return rows


def main(argv):
    if len(argv) != 2:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    rows = audit(*argv)
    for locale, row in rows.items():
        notes = ", ".join(f"{code}: {detail}" for code, detail in row["problems"]) or "ok"
        print(f"{locale}\t{row['length']}/{LIMIT}\t{notes}")
    return 1 if not rows or any(row["problems"] for row in rows.values()) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
