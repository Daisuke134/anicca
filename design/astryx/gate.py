#!/usr/bin/env python3
"""Stop a UI change that does not use Astryx, Anicca's design system.

Reads only the lines a change adds, so screens that already exist never fail.

  python3 design/astryx/gate.py              my branch and uncommitted work, against origin/main
  python3 design/astryx/gate.py --base REV   against REV

In GitHub Actions the base comes from the event. What each message means and what to use instead:
DESIGN.md, "The check". Exit 0 = pass, 1 = fix or record a reason, 2 = the check could not run.

It also stops words that rush, frighten or shame people (DESIGN.md, "A Buddhist company"), in screens and
in the app's text files.

When Astryx has no answer (a drawing, a brand asset, a platform rule), write the reason in the code:
  // astryx-exception: <reason>        on the line, or the line above
  // astryx-exception-file: <reason>   in the first 15 lines, for a whole file
"""
from __future__ import annotations

import argparse
import fnmatch
import json
import os
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
STYLE = {".css", ".scss", ".less"}
MARKUP = {".html", ".htm", ".vue", ".svelte"}
REACT = {".tsx", ".jsx"}
SCRIPT = {".js", ".mjs", ".ts"}
UNMAPPED = {".kt", ".dart"}
WORDS = {".strings", ".xcstrings"}  # the words of the iPhone app
WEB = STYLE | MARKUP | REACT | SCRIPT

PALETTE = "slate|gray|zinc|neutral|stone|red|orange|amber|yellow|lime|green|emerald|teal|cyan|sky|blue|indigo|violet|purple|fuchsia|pink|rose"
NAMED = "white|black|red|green|blue|gray|grey|orange|yellow|pink|purple|teal|mint|cyan|indigo|brown|gold|silver|navy|maroon|olive|lime|crimson|tomato|coral|beige|ivory"
NUMBER = r"(?:[2-9]|[1-9]\d)\d*(?:\.\d+)?"  # 0 and 1 (none, hairline) are fine
LENGTH = rf"(?<![\w.#-]){NUMBER}(?:px|rem|em|pt|vw|vh)\b"
VALUE = r"[^;{}\"'`<>]{0,300}?"  # one CSS value, never past its end, so long lines stay fast
END = r"(?=\s*(?:[;}\"'`<>!]|$))"
HEX = r"#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3,4})(?![\w-])"
MIXED_COLOR = rf"(?:{HEX}|\b(?:rgba?|hsla?|oklch|oklab|hwb)\(\s*[\d.])"
TYPED_COLOR = rf"(?:{MIXED_COLOR}|(?<![\w-])(?:{NAMED})(?![\w(-]))"
COLOR_CSS = r"(?:--[\w-]+|(?:[\w-]+-)?color|background(?:-image)?|border(?:-(?:top|right|bottom|left|inline|block))?|outline|fill|stroke|(?:box|text)-shadow)"
COLOR_JS = r"(?:\w*[cC]olor|background(?:Image)?|border(?:Top|Right|Bottom|Left)?|outline|fill|stroke|boxShadow|textShadow)"
SPACE_CSS = r"(?:padding|margin|gap|row-gap|column-gap)(?:-(?:top|right|bottom|left|inline|block)(?:-(?:start|end))?)?"

COLOR, TYPE, SHAPE, GAP, PUSHY = "color", "text size", "corner", "spacing", "words that push people"
SWIFT_RULES = [
    (COLOR, re.compile(r"\b(?:Color|UIColor)\(\s*(?:$|\.sRGB|\.displayP3|red:|white:|hue:|hex:|displayP3Red:)|(?<![\w(])red:\s*[\d.]+|#colorLiteral")),
    (COLOR, re.compile(rf"\bColor\.(?:{NAMED})\b|\.(?:foregroundStyle|foregroundColor|background|tint|fill|stroke)\([^)]{{0,300}}?(?<![\w)])\.(?:{NAMED})\b")),
    (TYPE, re.compile(r"\.system\(\s*size:|\bFont\.custom\(|\.font\(\s*\.custom\(|UIFont\.\w*[sS]ystemFont\(ofSize:")),
    (SHAPE, re.compile(rf"cornerRadius(?::\s*|\(\s*){NUMBER}|cornerSize:\s*CGSize\(\s*width:\s*{NUMBER}")),
    (GAP, re.compile(rf"\.padding\((?:[^()]{{0,200}},\s*)?{NUMBER}\s*\)|\bspacing:\s*{NUMBER}|\bEdgeInsets\([^)]{{0,200}}?:\s*{NUMBER}")),
]
WEB_RULES = [
    (COLOR, re.compile(rf"(?<![\w-]){COLOR_CSS}\s*:\s*{VALUE}{TYPED_COLOR}{VALUE}{END}")),
    (COLOR, re.compile(rf"\b{COLOR_JS}\s*(?::\s*[\"'`][^\"'`]{{0,300}}?{TYPED_COLOR}|=\s*\{{?\s*[\"'`][^\"'`]{{0,300}}?{MIXED_COLOR})|[\"'`]#(?:[0-9a-fA-F]{{8}}|[0-9a-fA-F]{{6}})[\"'`]")),
    (COLOR, re.compile(rf"(?<![\w-])(?:bg|text|border|ring|fill|stroke|from|to|via|shadow|outline|accent|decoration|divide)-(?:(?:{PALETTE})-\d{{2,3}}|white|black|\[#)")),
    (TYPE, re.compile(rf"(?<![\w-])font-size\s*:\s*{VALUE}[\d.]+(?:px|rem|em|pt|vw|%)|\bfontSize\s*[:=]\s*[{{'\"]*\d|(?<![\w-])font\s*:\s*{VALUE}{LENGTH}|(?<![\w-])text-\[\d")),
    (SHAPE, re.compile(rf"(?<![\w-])border(?:-\w+-\w+)?-radius\s*:\s*{VALUE}(?<![\w.#-]){NUMBER}|\bborderRadius\s*[:=]\s*[{{'\"]*{NUMBER}|(?<![\w-])rounded(?:-\w+)?-\[\d")),
    (GAP, re.compile(rf"(?<![\w-]){SPACE_CSS}\s*:\s*{VALUE}{LENGTH}|\b(?:padding|margin|gap)\w*\s*:\s*['\"]?{NUMBER}(?:px|rem|em)?['\"]?\s*[,}}]|(?<![\w-])(?:[pm][trblxyse]?|gap)-\[\d")),
]
# Words that push people by hurry, fear or shame. Only the plain cases; a reviewer looks for the rest.
PRESSURE = re.compile(
    r"\b(?:last chance|limited[- ]time (?:offer|deal|price|pricing|only|discount|release)|act (?:now|fast)|don['’]t miss out"
    r"|hurry(?=!|,| up| before)|only \d+ (?:left|spots?|seats?)|(?:offer|deal|price|discount|sale) (?:ends|expires)"
    r"|(?:lose|losing|break|breaking) your streak|no thanks, I (?:don['’]t|hate|prefer|['’]d rather)"
    r"|última oportunidad|última chance|dernière chance|letzte chance)\b"
    r"|期間限定(?!の許可)|本日限り|残りわずか|お急ぎ|お見逃しなく|ラストチャンス|最後のチャンス|まもなく終了"
    r"|今だけの?(?:お得|特別|価格|割引|限定|無料)|連続記録が(?:途切|消え|失)", re.I)
HREF = re.compile(r"""(?:href|id|for|data-[\w-]+|aria-[\w-]+)=["'{]*#[\w-]*|url\(#[\w-]+\)""")
RAW_PART = re.compile(r"<(button|input|select|textarea|dialog)\b")
VARIABLE = re.compile(r"var\(\s*(--[\w-]+)")
DRAWS = {
    ".swift": re.compile(r"\bsome View\b|:\s*\w*ButtonStyle\b|:\s*UIViewController\b"),
    ".html": re.compile(r"<body\b", re.I),
    ".vue": re.compile(r"<template\b", re.I),
    ".kt": re.compile(r"@Composable\b|\bsetContentView\(|\bandroid\.view\b"),
    ".dart": re.compile(r"\bWidget\s+build\("),
}
EXCEPTION = re.compile(r"astryx-exception:\s*(.+)")
FILE_EXCEPTION = re.compile(r"astryx-exception-file:\s*(.+)")
GUIDE = "https://github.com/Daisuke134/anicca/blob/main/DESIGN.md"
FIX = {
    COLOR: "use a color role: var(--color-…) or AstryxTokens.color.…",
    TYPE: "use a text role: var(--text-…-size) or AstryxTokens.font.…",
    SHAPE: "use a corner role: var(--radius-…) or AstryxTokens.radius.…",
    GAP: "use a spacing step: var(--spacing-…) or AstryxTokens.space.…",
    PUSHY: "say what is true and let them choose (DESIGN.md, \"A Buddhist company\")",
}


class CannotRun(Exception):
    pass


def git(repo: Path, *args: str) -> str:
    # Inside a git hook, GIT_DIR and friends point somewhere else, most of all in a linked worktree.
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    done = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, env=env)
    if done.returncode:
        raise CannotRun(f"git {args[0]}: {done.stderr.decode(errors='replace').strip()[:300]}")
    return done.stdout.decode(errors="replace")


def event() -> dict:
    path = os.environ.get("GITHUB_EVENT_PATH")
    if os.environ.get("GITHUB_ACTIONS") == "true" and path and Path(path).is_file():
        return json.loads(Path(path).read_text())
    return {}


def range_to_check(repo: Path, base: str | None) -> tuple[str, str | None]:
    """(base, head). head None means the files on disk, uncommitted work included."""
    if base:
        return base, None
    if os.environ.get("GITHUB_ACTIONS") == "true":
        # A pull request is checked out as the merge of main and the branch: its first parent is main.
        # A push to main is checked against the commit before it. Both checkouts can be shallow.
        parents = re.findall(r"^parent (\w+)", git(repo, "cat-file", "-p", "HEAD"), re.M)
        if not parents:
            raise CannotRun("HEAD has no parent to compare with")
        try:
            git(repo, "cat-file", "-e", f"{parents[0]}^{{commit}}")
        except CannotRun:
            git(repo, "fetch", "--no-tags", "--depth=1", "origin", parents[0])
        return parents[0], "HEAD"
    for main in ("origin/main", "github/main", "main"):
        try:
            git(repo, "rev-parse", "--verify", "--quiet", f"{main}^{{commit}}")
        except CannotRun:
            continue
        try:
            return git(repo, "merge-base", "HEAD", main).strip(), None
        except CannotRun:
            raise CannotRun(f"this clone is too shallow to compare with {main}; run: git fetch --unshallow") from None
    raise CannotRun("no main branch to compare with; run: git fetch origin main:refs/remotes/origin/main")


def ignored(path: str, config: dict) -> bool:
    return any(fnmatch.fnmatch(path, pattern) for pattern in config["ignore"])


def is_ui(path: str, config: dict) -> bool:
    suffix = Path(path).suffix.lower()
    if ignored(path, config):
        return False
    if suffix in SCRIPT:  # most scripts draw nothing; the folders that do are listed
        return any(fnmatch.fnmatch(path, pattern) for pattern in config["scripts_that_draw"])
    return suffix == ".swift" or suffix in WEB or suffix in UNMAPPED or suffix in WORDS


def changes(repo: Path, base: str, head: str | None):
    """Added lines per file as {path: (is_new_file, [(line_number, text)])}, removed lines per file, all removed lines."""
    revs = [base] + ([head] if head else [])
    text = git(repo, "-c", "core.quotepath=off", "diff", "--no-ext-diff", "--no-color", "-U0", "-M",
               "--src-prefix=a/", "--dst-prefix=b/", *revs, "--")
    added: dict[str, tuple[bool, list[tuple[int, str]]]] = {}
    removed: Counter[str] = Counter()
    removed_in: dict[str, list[str]] = {}
    path, new, line, in_hunk = None, False, 0, False
    for row in text.split("\n"):
        if row.startswith("diff --git "):
            path, new, in_hunk = None, False, False
        elif not in_hunk and row.startswith("new file mode"):
            new = True
        elif not in_hunk and row.startswith("+++ "):
            path = None if row == "+++ /dev/null" else row[6:].rstrip("\t")
            if path:
                added[path] = (new, [])
        elif row.startswith("@@ "):
            in_hunk = True
            line = int(re.match(r"@@ -\S+ \+(\d+)", row).group(1))
        elif in_hunk and row.startswith("+") and path:
            added[path][1].append((line, row[1:]))
            line += 1
        elif in_hunk and row.startswith("-"):
            removed[row[1:].strip()] += 1
            removed_in.setdefault(path or "", []).append(row[1:])
    if head is None:
        for path in git(repo, "ls-files", "--others", "--exclude-standard", "-z").split("\0"):
            if path:
                try:
                    lines = (repo / path).read_text(errors="strict").split("\n")
                except (UnicodeDecodeError, OSError):
                    continue
                added[path] = (True, list(enumerate(lines, 1)))
    return added, removed_in, removed


def read(repo: Path, head: str | None, path: str) -> str:
    if head:
        return git(repo, "show", f"{head}:{path}")
    return (repo / path).read_text(errors="replace")


def token_names() -> set[str]:
    """Every Astryx variable Anicca's themes define, from the token files next to this script."""
    files = [*HERE.glob("*.tokens.css"), *HERE.glob("dist/*.tokens.css")]
    return {name for file in files for name in re.findall(r"^\s*(--[\w-]+):", file.read_text(), re.M)}


def uses_astryx(text: str, tokens: set[str]) -> bool:
    return "@astryxdesign/" in text or "AstryxTokens." in text or not tokens.isdisjoint(VARIABLE.findall(text))


def without_comments(rows: list[str], suffix: str) -> list[str]:
    """The same lines with comments blanked. A block that never closes is not a comment (globs, "image/*")."""
    marks = [("/*", "*/")] + ([("<!--", "-->")] if suffix in MARKUP else [])
    text = "\n".join(rows)
    for start, end in marks:
        pattern = rf"(?<![^\s;{{}}()>,]){re.escape(start)}.*?{re.escape(end)}"
        text = re.sub(pattern, lambda hit: re.sub(r"[^\n]", " ", hit.group(0)), text, flags=re.S)
    if suffix not in STYLE:
        text = re.sub(r"(?<![^\s;{}(),])//[^\n]*", "", text)
    return text.split("\n")


def dependencies(text: str) -> set[str]:
    try:
        package = json.loads(text)
    except ValueError:
        return set()
    return set(package.get("dependencies") or {})


def app_uses_astryx(repo: Path, head: str | None, path: str) -> bool:
    for folder in Path(path).parents:
        try:
            text = read(repo, head, str(folder / "package.json"))
        except (CannotRun, OSError):
            continue
        return "@astryxdesign/core" in dependencies(text)
    return False


def values(text: str, rules, parts: bool) -> list[tuple[str, str]]:
    """What a line types by hand, as (kind, exactly what was typed)."""
    code = HREF.sub("", text)
    found = [(kind, hit.group(0).strip()) for kind, rule in rules for hit in rule.finditer(code)]
    return found + ([(f"raw <{hit.group(1)}>", hit.group(0)) for hit in RAW_PART.finditer(code)] if parts else [])


def reason(match: re.Match | None) -> str | None:
    text = match.group(1).strip().rstrip("*/->}").strip() if match else ""
    return text if len(text) >= 15 else None


def check(repo: Path, base: str, head: str | None, config: dict) -> tuple[list[str], list[str], int]:
    added, removed_in, removed = changes(repo, base, head)
    problems, exceptions, seen = [], [], 0
    tokens = token_names()

    for path, (_, lines) in sorted(added.items()):
        if Path(path).name == "package.json" and lines and not ignored(path, config):
            now = dependencies(read(repo, head, path))
            try:
                before = dependencies(git(repo, "show", f"{base}:{path}"))
            except CannotRun:
                before = set()
            if "react-dom" in now - before and "@astryxdesign/core" not in now:
                problems.append(f"{path}: new React app without @astryxdesign/core. Start it as DESIGN.md, \"React\" says.")
        if not is_ui(path, config) or not lines:
            continue
        seen += 1
        suffix = Path(path).suffix.lower()
        whole = read(repo, head, path)
        rows = whole.split("\n")
        why = next((r for row in rows[:15] if (r := reason(FILE_EXCEPTION.search(row)))), None)
        if why:
            exceptions.append(f"{path}: {why}")
            continue
        draws = DRAWS.get(suffix)
        if suffix in UNMAPPED:
            if added[path][0] and draws.search(whole) and suffix not in config.get("kinds_with_a_row", []):
                problems.append(f"{path}: this kind of screen has no row in DESIGN.md yet. Add the row, and {suffix} "
                                "to kinds_with_a_row in design/astryx/gate.json.")
            continue
        if added[path][0] and suffix not in SCRIPT | WORDS and (draws is None or draws.search(whole)) and not uses_astryx(whole, tokens):
            if suffix not in REACT or "className" in whole or "style=" in whole:
                problems.append(f"{path}: new screen that does not use Astryx. See the row for this kind of screen in DESIGN.md.")
        rules = SWIFT_RULES if suffix == ".swift" else [] if suffix in WORDS else WEB_RULES
        rules = [*rules, (PUSHY, PRESSURE)]
        parts = suffix in REACT and app_uses_astryx(repo, head, path)
        code = without_comments(rows, suffix)
        # Editing the words on an old line keeps its old values; only values the change brings in count.
        old = Counter(value for text in removed_in.get(path, []) for value in values(text, rules, parts))
        for number, text in lines:
            stripped = text.strip()
            if removed[stripped] > 0:  # moved, not written
                removed[stripped] -= 1
                continue
            found = {}
            for value in values(code[number - 1], rules, parts):
                if old[value] > 0:
                    old[value] -= 1
                else:
                    found.setdefault(*value)
            if not found:
                continue
            above = rows[number - 2] if number >= 2 else ""
            why = reason(EXCEPTION.search(text)) or reason(EXCEPTION.search(above))
            if why:
                exceptions.append(f"{path}:{number}: {why}")
                continue
            for kind, typed in found.items():
                fix = FIX.get(kind, "use the Astryx component (npx astryx search)")
                what = kind if kind == PUSHY else f"{kind} typed by hand"
                problems.append(f"{path}:{number}: {what} ({typed[:60]}); {fix}")
    return problems, exceptions, seen


def main() -> int:
    parser = argparse.ArgumentParser(description="Stop a UI change that does not use Astryx.")
    parser.add_argument("--base", help="compare with this revision")
    parser.add_argument("--head", help="compare this revision instead of the files on disk")
    parser.add_argument("--repo", type=Path, help="repository root (default: the one this file is in)")
    parser.add_argument("--config", type=Path, default=HERE / "gate.json")
    args = parser.parse_args()
    try:
        repo = args.repo or Path(git(HERE, "rev-parse", "--show-toplevel").strip())
        config = json.loads(args.config.read_text())
        base, head = range_to_check(repo, args.base)
        problems, exceptions, seen = check(repo, base, args.head or head, config)
    except (CannotRun, OSError, ValueError) as error:
        print(f"ASTRYX_GATE_ERROR: {error}", file=sys.stderr)
        return 2

    for line in exceptions:
        print(f"recorded reason  {line}")
    shown = problems[:60]
    for line in shown:
        print(f"FAIL  {line}")
    if len(problems) > len(shown):
        print(f"… and {len(problems) - len(shown)} more")
    number = (event().get("pull_request") or {}).get("number")
    in_actions = os.environ.get("GITHUB_ACTIONS") == "true"
    if problems and in_actions and (number or 0) < config["first_enforced_pr"]:
        what = f"PR #{number} was opened before the rule" if number else "this is already merged"
        print(f"ASTRYX_GATE_NOTICE: {what}, so nothing is blocked. files={seen} to_fix={len(problems)}")
        return 0
    if problems:
        print(f"ASTRYX_GATE_FAIL files={seen} to_fix={len(problems)}. How to fix each one, or record a reason: {GUIDE}", file=sys.stderr)
        return 1
    print(f"ASTRYX_GATE_PASS files={seen} recorded_reasons={len(exceptions)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
