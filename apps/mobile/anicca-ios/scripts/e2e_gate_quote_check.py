#!/usr/bin/env python3
"""Compare two Maestro hierarchies. Default: quote text. --goals: V13 goal tap. --habits: read-only inferred habit menu.

The runner reads the JSON verdict. Neither comparison proves autonomous motion.
"""

import argparse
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


def _present(hierarchy, identifier):
    try:
        if hierarchy.lstrip().startswith("<"):
            nodes = (node.attrib for node in ET.fromstring(hierarchy).iter())
        else:
            nodes = _attributes(json.loads(hierarchy))
        return any(attrs.get("resource-id") == identifier for attrs in nodes)
    except (ET.ParseError, ValueError, AttributeError, TypeError):
        return False


def compare_habits(h0, h1):
    menu = _present(h1, "v13-menu-habits")
    no_goal = not _present(h1, "v13-menu-goal") and not _present(h1, "v13-menu-goal-save")
    no_tab3 = not _present(h0, "v13-tab-3") and not _present(h1, "v13-tab-3")
    passed = bool(menu and no_goal and no_tab3)
    return {"status": "passed" if passed else "failed", "menu_habits": menu,
            "manual_goal_field": not no_goal, "fifth_tab_present": not no_tab3,
            "detail": ("Menu shows read-only inferred habits with no manual goal input and no fifth tab"
                       if passed else "Expected v13-menu-habits, no v13-menu-goal, and no v13-tab-3")}


def _goal_count(hierarchy):
    label = _extract(hierarchy, "v13-header-goals-pill")
    # SwiftUI may expose the localized accessibility label or just the count.
    count = re.fullmatch(r"[^0-9/]*([01])(?:/| of )([1-9][0-9]*)", label or "")
    return "/".join(count.groups()) if count else None


def compare(h0, h1, *, goals=False):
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
    parser.add_argument("--goals", action="store_true")
    parser.add_argument("--habits", action="store_true")
    args = parser.parse_args()
    if args.habits:
        verdict = compare_habits(args.t0.read_text(encoding="utf-8"),
                                 args.t1.read_text(encoding="utf-8"))
    else:
        verdict = compare(args.t0.read_text(encoding="utf-8"),
                          args.t1.read_text(encoding="utf-8"), goals=args.goals)
    print(json.dumps(verdict, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
