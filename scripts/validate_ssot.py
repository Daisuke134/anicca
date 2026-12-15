#!/usr/bin/env python3
"""Deterministic SSOT guardrail validator for Daisuke134/anicca/COMPANY.md."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
COMPANY_MD = ROOT / "COMPANY.md"

REQUIRED_SUBSTRINGS = [
    "keiodaisuke@gmail.com",
    "https://docs.google.com/presentation/d/pitch/ANICCA-PITCH-DECK.pptx/edit",
    "We simulate human behavior to end obsession.",
    "4.53★",
    "300 MAU",
]

FORBIDDEN_ACTIVE_PATTERNS = [
    "Contact Email**: `anicca-agent@inkboxmail.com`",
    "$2,188 cumulative",
]


def main() -> int:
    if not COMPANY_MD.exists():
        print("FAIL: COMPANY.md not found at monorepo root.", file=sys.stderr)
        return 1

    text = COMPANY_MD.read_text(encoding="utf-8")
    errors = []

    for req in REQUIRED_SUBSTRINGS:
        if req not in text:
            errors.append(f"Missing required canonical string: {req}")

    for bad in FORBIDDEN_ACTIVE_PATTERNS:
        if bad in text:
            errors.append(f"Forbidden stale string detected: {bad}")

    if errors:
        for err in errors:
            print(f"FAIL: {err}", file=sys.stderr)
        return 1

    pitch_file = Path("pitch/ANICCA-PITCH-DECK.pptx")
    if not pitch_file.exists():
        errors.append("Missing canonical pitch deck: pitch/ANICCA-PITCH-DECK.pptx")
        sys.exit(1)
    print("PASS: COMPANY.md SSOT validation succeeded.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
