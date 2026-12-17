"""Deterministic audit for RULE PUBLIC-ENGLISH-FIRST (2026-12-17 JST).

Ensures public primary routes and English-primary public documents declare
English as primary language and do not accidentally serve non-English copy
as the primary body (while allowing explicit secondary localized routes
such as /ja or /managerbench/ja).
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from typing import Any, Iterable

HTML_LANG_RE = re.compile(r"<html\b[^>]*\blang=[\"']([a-zA-Z-]+)[\"']", re.IGNORECASE)
CJK_KANA_RE = re.compile(r"[\u3040-\u30ff\u4e00-\u9fff]")
STRIP_TAGS_RE = re.compile(r"<(script|style)\b[^>]*>.*?</\1>|<[^>]+>", re.IGNORECASE | re.DOTALL)


@dataclass(frozen=True)
class EnglishFirstReport:
    total_pages: int
    primary_pages_checked: int
    secondary_pages_skipped: int
    violations: list[dict[str, str]]
    passed: bool

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _cjk_ratio(text: str) -> float:
    plain = STRIP_TAGS_RE.sub(" ", text)
    chars = [ch for ch in plain if not ch.isspace()]
    if not chars:
        return 0.0
    cjk = sum(1 for ch in chars if CJK_KANA_RE.match(ch))
    return cjk / len(chars)


def audit_public_english_first(
    pages: Iterable[dict[str, Any]],
    *,
    max_primary_cjk_ratio: float = 0.05,
) -> EnglishFirstReport:
    total = 0
    primary_checked = 0
    secondary_skipped = 0
    violations: list[dict[str, str]] = []

    for idx, page in enumerate(pages):
        total += 1
        route = str(page.get("route") or f"page#{idx}").strip()
        is_secondary = bool(page.get("is_secondary_locale", False))
        if is_secondary:
            secondary_skipped += 1
            continue

        primary_checked += 1
        content = str(page.get("content") or "")
        is_html = bool(page.get("is_html", False))

        if is_html:
            m = HTML_LANG_RE.search(content)
            if not m:
                violations.append({"route": route, "reason": "missing_html_lang_attribute"})
            elif not m.group(1).lower().startswith("en"):
                violations.append({"route": route, "reason": f"primary_html_lang_not_en:{m.group(1)}"})

        ratio = _cjk_ratio(content)
        if ratio > max_primary_cjk_ratio:
            violations.append({"route": route, "reason": f"primary_page_cjk_ratio_exceeded:{ratio:.3f}"})

    return EnglishFirstReport(
        total_pages=total,
        primary_pages_checked=primary_checked,
        secondary_pages_skipped=secondary_skipped,
        violations=violations,
        passed=len(violations) == 0,
    )
