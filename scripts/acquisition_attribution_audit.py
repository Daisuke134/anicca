"""Acquisition attribution, closed-window alignment, and X draft dedup guard (R-05).

Enforces:
- Closed-window date alignment: rejects attributing installs/revenue across
  mismatched date windows or incomplete/open dates.
- Duplicate X/social draft detection by normalized text hash before posting.
- End-to-end campaign funnel tracking:
  post_id -> app_version -> first_downloads -> first_value -> d7_retained -> paid_usd,
  requiring explicit approval before counting live campaign posts.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import asdict, dataclass
from datetime import date
from typing import Any, Iterable


@dataclass(frozen=True)
class AcquisitionAuditReport:
    total_campaigns: int
    attributed_campaigns: int
    duplicate_draft_ids: list[str]
    total_first_downloads: int
    total_first_value: int
    total_d7_retained: int
    total_paid_usd: float
    violations: list[dict[str, str]]
    passed: bool

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _normalize_draft_hash(text: str) -> str:
    norm = re.sub(r"\s+", " ", text.strip().lower())
    return hashlib.sha256(norm.encode("utf-8")).hexdigest()[:16]


def _parse_date(val: Any) -> date | None:
    if not isinstance(val, str):
        return None
    try:
        return date.fromisoformat(val.strip())
    except ValueError:
        return None


def audit_acquisition_campaigns(
    campaigns: Iterable[dict[str, Any]],
    *,
    closed_through_date: str,
) -> AcquisitionAuditReport:
    cutoff = _parse_date(closed_through_date)
    if cutoff is None:
        raise ValueError(f"Invalid closed_through_date: {closed_through_date}")

    violations: list[dict[str, str]] = []
    seen_draft_hashes: dict[str, str] = {}
    duplicate_draft_ids: list[str] = []

    total = 0
    attributed = 0
    total_downloads = 0
    total_first_value = 0
    total_retained = 0
    total_paid_usd = 0.0

    for idx, c in enumerate(campaigns):
        total += 1
        cid = str(c.get("campaign_id") or c.get("post_id") or f"campaign#{idx}").strip()
        c_violations: list[str] = []

        if c.get("approval_status") != "approved":
            c_violations.append("unapproved_campaign_post")

        if not str(c.get("app_version") or "").strip():
            c_violations.append("missing_app_version")

        # Duplicate social draft text detection
        draft_text = str(c.get("draft_text") or "").strip()
        if draft_text:
            h = _normalize_draft_hash(draft_text)
            if h in seen_draft_hashes:
                duplicate_draft_ids.append(cid)
                c_violations.append(f"duplicate_draft_text_of:{seen_draft_hashes[h]}")
            else:
                seen_draft_hashes[h] = cid

        # Closed-window alignment check
        post_start = _parse_date(c.get("post_window_start"))
        post_end = _parse_date(c.get("post_window_end"))
        asc_start = _parse_date(c.get("store_window_start"))
        asc_end = _parse_date(c.get("store_window_end"))
        if not (post_start and post_end and asc_start and asc_end):
            c_violations.append("missing_or_invalid_window_dates")
        else:
            if post_end > cutoff or asc_end > cutoff:
                c_violations.append("incomplete_open_date_window")
            if (post_start, post_end) != (asc_start, asc_end):
                c_violations.append("mismatched_post_and_store_windows")

        # Funnel numeric validation
        dl = c.get("first_downloads", 0)
        fv = c.get("first_value", 0)
        ret = c.get("d7_retained", 0)
        paid = c.get("paid_usd", 0.0)
        if any(isinstance(v, bool) or not isinstance(v, (int, float)) or v < 0 for v in (dl, fv, ret, paid)):
            c_violations.append("invalid_funnel_metrics")
        elif fv > dl or ret > dl:
            c_violations.append("funnel_monotonicity_violation")

        if c_violations:
            for reason in c_violations:
                violations.append({"campaign_id": cid, "reason": reason})
        else:
            attributed += 1
            total_downloads += int(dl)
            total_first_value += int(fv)
            total_retained += int(ret)
            total_paid_usd += float(paid)

    return AcquisitionAuditReport(
        total_campaigns=total,
        attributed_campaigns=attributed,
        duplicate_draft_ids=duplicate_draft_ids,
        total_first_downloads=total_downloads,
        total_first_value=total_first_value,
        total_d7_retained=total_retained,
        total_paid_usd=round(total_paid_usd, 2),
        violations=violations,
        passed=len(violations) == 0,
    )
