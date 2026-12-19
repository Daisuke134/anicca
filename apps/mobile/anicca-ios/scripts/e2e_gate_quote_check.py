#!/usr/bin/env python3
"""Compare two Maestro hierarchies. Default: quote text; --tabs: current dock; --goals: legacy goal tap.

The runner reads the JSON verdict. Neither comparison proves autonomous motion.
"""

import argparse
from collections import Counter
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET

TEXT_ATTRS = ("accessibilityText", "text", "value", "label")


def _attributes(node):
    yield node.get("attributes") or {}
    for child in node.get("children") or []:
        yield from _attributes(child)


def _extract(hierarchy, identifier):
    """Require a single exact resource-id in a structured JSON or XML dump."""
    try:
        if hierarchy.lstrip().startswith("<"):
            nodes = (node.attrib for node in ET.fromstring(hierarchy).iter())
        else:
            nodes = _attributes(json.loads(hierarchy))
        matches = [attrs for attrs in nodes if attrs.get("resource-id") == identifier]
    except (ET.ParseError, ValueError, AttributeError, TypeError):
        return None
    if len(matches) != 1:
        return None
    for attr in TEXT_ATTRS:
        value = matches[0].get(attr)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return None


def extract_quote_text(hierarchy: str):
    return _extract(hierarchy, "quote-text")


def _goal_count(hierarchy):
    label = _extract(hierarchy, "v13-header-goals-pill")
    # SwiftUI may expose the localized accessibility label or just the count.
    count = re.fullmatch(r"[^0-9/]*([01])(?:/| of )([1-9][0-9]*)", label or "")
    return "/".join(count.groups()) if count else None


VISIBLE_TABS = Counter(f"v13-tab-{i}" for i in (0, 1, 2, 4))


def _dock_tabs(hierarchy):
    try:
        if hierarchy.lstrip().startswith("<"):
            nodes = (node.attrib for node in ET.fromstring(hierarchy).iter())
        else:
            nodes = _attributes(json.loads(hierarchy))
        ids = [entry.get("resource-id", "") for entry in nodes]
        if "v13-header-goals-pill" in ids:
            return None
        return sorted(i for i in ids if isinstance(i, str) and i.startswith("v13-tab-"))
    except (ET.ParseError, ValueError, AttributeError, TypeError):
        return None


def compare(h0, h1, *, goals=False, tabs=False):
    if tabs:
        t0, t1 = _dock_tabs(h0), _dock_tabs(h1)
        passed = all(Counter(value or []) == VISIBLE_TABS for value in (t0, t1))
        return {
            "status": "passed" if passed else "failed", "t0": t0, "t1": t1,
            "detail": "Exactly tabs 0, 1, 2 and 4 required at both Home snapshots; no Goals pill",
        }
    extract = _goal_count if goals else extract_quote_text
    t0, t1 = extract(h0), extract(h1)
    if goals:
        passed = bool(t0 and t0.startswith("0/") and t1 == "1/" + t0[2:])
        detail = ("Goal tap changed the completed count from zero to one" if passed
                  else "Expected a single goal counter changing from 0/N to 1/N")
    else:
        passed = bool(t0 and t1 and t0 != t1)
        detail = ("Quote text differs between snapshots" if passed
                  else "Missing, ambiguous or unchanged quote text")
    return {"status": "passed" if passed else "failed", "t0": t0, "t1": t1, "detail": detail}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("t0", type=Path)
    parser.add_argument("t1", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--goals", action="store_true")
    mode.add_argument("--tabs", action="store_true")
    args = parser.parse_args()
    verdict = compare(args.t0.read_text(encoding="utf-8"),
                      args.t1.read_text(encoding="utf-8"), goals=args.goals, tabs=args.tabs)
    print(json.dumps(verdict, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
