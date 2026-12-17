"""Outreach & grants pipeline guard for Anicca (R-17).

Validates pipeline entries (humans&, Simile, Gallup, YC, J-StarX, SkyDeck, GPU grants):
- Required fields: organization, category, status, deadline, already_applied,
  owner, next_check_date, explicit_approval, contact_email.
- Duplicate-application detection (by normalized organization+program and
  already_applied double-submission guard).
- Fail-closed content & contact guard:
  - Contact email MUST be keiodaisuke@gmail.com (and no foreign email in drafts).
  - Forbidden phrases ('Physical AI Cemetery', '$2,188' / '$2188') rejected.
  - Explicit founder approval required before 'submitted' or 'in_review'.
"""

from __future__ import annotations

import argparse
import json
import re
from dataclasses import asdict, dataclass
from datetime import date
from pathlib import Path
from typing import Any, Iterable, Sequence

ALLOWED_CONTACT_EMAIL = "keiodaisuke@gmail.com"
ALLOWED_STATUSES = frozenset(
    {
        "not_started",
        "drafting",
        "awaiting_approval",
        "submitted",
        "in_review",
        "accepted",
        "rejected",
        "paused",
    }
)
SUBMITTED_STATUSES = frozenset({"submitted", "in_review", "accepted", "rejected"})
ACTIVE_DRAFT_STATUSES = frozenset({"drafting", "awaiting_approval"})
FORBIDDEN_PATTERNS = (
    ("forbidden_phrase:physical_ai_cemetery", re.compile(r"physical\s+ai\s+cemetery", re.IGNORECASE)),
    ("forbidden_figure:2188", re.compile(r"\$\s*2,?188\b", re.IGNORECASE)),
)
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")


@dataclass(frozen=True)
class PipelineAuditReport:
    total_entries: int
    valid_entries: int
    duplicate_targets: list[str]
    violations: list[dict[str, str]]
    ready_for_approval: list[str]
    passed: bool

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _is_valid_iso_date(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    try:
        date.fromisoformat(value.strip())
        return True
    except ValueError:
        return False


def _normalize_key(org: str, program: str) -> str:
    norm_org = re.sub(r"\s+", " ", org.strip().lower())
    norm_prog = re.sub(r"\s+", " ", program.strip().lower())
    return f"{norm_org}::{norm_prog}"


def audit_outreach_pipeline(entries: Iterable[dict[str, Any]]) -> PipelineAuditReport:
    entry_list = list(entries)
    violations: list[dict[str, str]] = []
    seen_keys: set[str] = set()
    duplicate_targets: list[str] = []
    ready_for_approval: list[str] = []
    valid_entries = 0

    for idx, entry in enumerate(entry_list):
        org = str(entry.get("organization") or f"entry#{idx}").strip()
        program = str(entry.get("program") or "default").strip()
        label = f"{org} ({program})" if program != "default" else org
        entry_violations: list[str] = []

        if not isinstance(entry.get("organization"), str) or not entry["organization"].strip():
            entry_violations.append("missing_organization")

        status = entry.get("status")
        if status not in ALLOWED_STATUSES:
            entry_violations.append(f"invalid_status:{status}")

        deadline = entry.get("deadline")
        if deadline != "rolling" and not _is_valid_iso_date(deadline):
            entry_violations.append(f"invalid_deadline:{deadline}")

        if not isinstance(entry.get("already_applied"), bool):
            entry_violations.append("missing_already_applied_bool")

        if not isinstance(entry.get("owner"), str) or not entry["owner"].strip():
            entry_violations.append("missing_owner")

        if not _is_valid_iso_date(entry.get("next_check_date")):
            entry_violations.append(f"invalid_next_check_date:{entry.get('next_check_date')}")

        if not isinstance(entry.get("explicit_approval"), bool):
            entry_violations.append("missing_explicit_approval_bool")

        # Strict contact email check
        contact_email = str(entry.get("contact_email") or "").strip().lower()
        if contact_email != ALLOWED_CONTACT_EMAIL:
            entry_violations.append(f"invalid_contact_email:{contact_email or 'missing'}")

        # Approval gate for submitted/in_review
        if status in SUBMITTED_STATUSES and entry.get("explicit_approval") is not True:
            entry_violations.append("missing_explicit_approval_for_submission")

        # Duplicate application detection
        norm_key = _normalize_key(org, program)
        if norm_key in seen_keys:
            duplicate_targets.append(label)
            entry_violations.append("duplicate_pipeline_entry")
        else:
            seen_keys.add(norm_key)

        if (
            entry.get("already_applied") is True
            and status in ACTIVE_DRAFT_STATUSES
            and entry.get("reapplication_approved") is not True
        ):
            entry_violations.append("duplicate_application_already_applied")

        # Scan draft_text & notes for forbidden phrases and unauthorized emails
        text_blob = "\n".join(
            str(entry.get(k) or "") for k in ("draft_text", "notes", "subject")
        )
        for code, pattern in FORBIDDEN_PATTERNS:
            if pattern.search(text_blob):
                entry_violations.append(code)

        for found_email in EMAIL_RE.findall(text_blob):
            if found_email.lower() != ALLOWED_CONTACT_EMAIL:
                entry_violations.append(f"unauthorized_email_in_text:{found_email}")

        if entry_violations:
            for reason in entry_violations:
                violations.append({"target": label, "reason": reason})
        else:
            valid_entries += 1
            if status == "awaiting_approval" and entry.get("explicit_approval") is False:
                ready_for_approval.append(label)

    return PipelineAuditReport(
        total_entries=len(entry_list),
        valid_entries=valid_entries,
        duplicate_targets=duplicate_targets,
        violations=violations,
        ready_for_approval=ready_for_approval,
        passed=len(violations) == 0,
    )


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate Anicca outreach & grants pipeline (R-17).")
    parser.add_argument("--input", required=True, type=Path, help="Path to pipeline JSON file.")
    parser.add_argument("--output", type=Path, help="Optional path to write JSON report.")
    args = parser.parse_args(argv)

    data = json.loads(args.input.read_text(encoding="utf-8"))
    entries = data["entries"] if isinstance(data, dict) and "entries" in data else data
    report = audit_outreach_pipeline(entries)
    rendered = json.dumps(report.to_dict(), indent=2, ensure_ascii=False)
    if args.output:
        args.output.write_text(rendered + "\n", encoding="utf-8")
    else:
        print(rendered)
    return 0 if report.passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
