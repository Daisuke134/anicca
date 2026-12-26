#!/usr/bin/env python3
"""Compare two Maestro hierarchies. Default: quote text. --goals: V13 goal tap. --menu: chat settings.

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


def _identifiers(hierarchy):
    try:
        if hierarchy.lstrip().startswith("<"):
            nodes = (node.attrib for node in ET.fromstring(hierarchy).iter())
        else:
            nodes = _attributes(json.loads(hierarchy))
        return {attrs.get("resource-id") for attrs in nodes}
    except (ET.ParseError, ValueError, AttributeError, TypeError):
        return set()


def compare_menu(h0, h1):
    home, menu = _identifiers(h0), _identifiers(h1)
    reminders = "v13-menu-reminders" in menu
    close = "v13-menu-close" in menu
    habits = bool(menu & {"v13-menu-habits", "v13-menu-habits-empty", "v13-menu-habit-row"})
    goal = bool(menu & {"v13-menu-goal", "v13-menu-goal-save"})
    # The dock is home, talk, interview, reflection and share. Any other tab is a retired or stray one.
    known = {f"v13-tab-{n}" for n in range(5)}
    tab = any(str(i).startswith("v13-tab-") and i not in known for i in home | menu)
    passed = "v13-chat-first-message" in home and reminders and close and not (habits or goal or tab)
    return {"status": "passed" if passed else "failed", "menu_reminders": reminders,
            "menu_close": close, "menu_habits": habits, "manual_goal_field": goal,
            "unexpected_tab": tab,
            "detail": ("Chat menu shows notification settings and close without habits or manual goals"
                       if passed else "Expected chat home, settings and close without habits, goal fields or an unexpected tab")}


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
    parser.add_argument("--menu", action="store_true")
    args = parser.parse_args()
    if args.menu:
        verdict = compare_menu(args.t0.read_text(encoding="utf-8"),
                                 args.t1.read_text(encoding="utf-8"))
    else:
        verdict = compare(args.t0.read_text(encoding="utf-8"),
                          args.t1.read_text(encoding="utf-8"), goals=args.goals)
    print(json.dumps(verdict, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
