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
import math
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


def _identifier(value: Any) -> str:
    return value.strip() if isinstance(value, str) else ""


def _nonnegative_finite_revenue(value: Any) -> float | None:
    if type(value) not in (int, float):
        return None
    try:
        revenue = float(value)
    except OverflowError:
        return None
    return revenue if math.isfinite(revenue) and revenue >= 0 else None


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

    seen_campaign_ids: set[str] = set()
    seen_post_ids: set[str] = set()

    total = 0
    attributed = 0
    total_downloads = 0
    total_first_value = 0
    total_retained = 0
    total_paid_usd = 0.0

    for idx, c in enumerate(campaigns):
        total += 1
        campaign_id = _identifier(c.get("campaign_id"))
        post_id = _identifier(c.get("post_id"))
        cid = campaign_id or post_id or f"campaign#{idx}"
        c_violations: list[str] = []
        if not (campaign_id or post_id):
            c_violations.append("missing_campaign_or_post_id")
        if campaign_id and campaign_id in seen_campaign_ids:
            c_violations.append("duplicate_campaign_id")
        if post_id and post_id in seen_post_ids:
            c_violations.append("duplicate_post_id")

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
            if post_start > post_end or asc_start > asc_end:
                c_violations.append("reversed_date_window")
            if post_end > cutoff or asc_end > cutoff:
                c_violations.append("incomplete_open_date_window")
            if (post_start, post_end) != (asc_start, asc_end):
                c_violations.append("mismatched_post_and_store_windows")

        # Funnel numeric validation
        dl = c.get("first_downloads")
        fv = c.get("first_value")
        ret = c.get("d7_retained")
        paid = _nonnegative_finite_revenue(c.get("paid_usd"))
        if any(type(v) is not int or v < 0 for v in (dl, fv, ret)) or paid is None:
            c_violations.append("invalid_funnel_metrics")
        elif fv > dl or ret > dl:
            c_violations.append("funnel_monotonicity_violation")
        elif not math.isfinite(total_paid_usd + paid):
            c_violations.append("funnel_revenue_total_overflow")

        if c_violations:
            for reason in c_violations:
                violations.append({"campaign_id": cid, "reason": reason})
        else:
            attributed += 1
            if campaign_id:
                seen_campaign_ids.add(campaign_id)
            if post_id:
                seen_post_ids.add(post_id)
            total_downloads += dl
            total_first_value += fv
            total_retained += ret
            total_paid_usd += paid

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
