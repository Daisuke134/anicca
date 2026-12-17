"""Deterministic audit for RULE FREE-OSS-FIRST (2026-12-17 JST).

Validates open-source adoption candidates before building or buying:
- Permissive OSI license allowlist (MIT, Apache-2.0, BSD-2-Clause, BSD-3-Clause, ISC, MPL-2.0).
- Rejects archived repositories (fail-closed).
- Requires security review, maintenance status, and operating requirements.
- Enforces honest measurement reporting: 'measured' requires evidence_uri;
  'not_yet_measured' must be stated explicitly (never fabricate lift).
"""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Iterable, Sequence

PERMISSIVE_OSI_LICENSES = frozenset(
    {"MIT", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause", "ISC", "MPL-2.0"}
)
VALID_MAINTENANCE = frozenset({"active", "maintenance_only"})
VALID_MEASUREMENT_STATUS = frozenset({"measured", "not_yet_measured"})


@dataclass(frozen=True)
class OssAdoptionReport:
    total_candidates: int
    valid_candidates: int
    measured_count: int
    not_yet_measured_count: int
    violations: list[dict[str, str]]
    passed: bool

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def audit_oss_registry(candidates: Iterable[dict[str, Any]]) -> OssAdoptionReport:
    violations: list[dict[str, str]] = []
    total = 0
    valid = 0
    measured_count = 0
    not_yet_measured_count = 0

    for idx, item in enumerate(candidates):
        total += 1
        repo = str(item.get("repo") or f"candidate#{idx}").strip()
        item_violations: list[str] = []

        if not str(item.get("problem_domain") or "").strip():
            item_violations.append("missing_problem_domain")

        url = str(item.get("url") or "").strip()
        if not url.startswith("https://"):
            item_violations.append("invalid_or_missing_https_url")

        lic = str(item.get("license") or "").strip()
        if lic not in PERMISSIVE_OSI_LICENSES:
            item_violations.append(f"non_permissive_or_unknown_license:{lic or 'missing'}")

        if item.get("archived") is not False:
            item_violations.append("repository_archived_or_unverified")

        maint = str(item.get("maintenance_status") or "").strip()
        if maint not in VALID_MAINTENANCE:
            item_violations.append(f"invalid_maintenance_status:{maint or 'missing'}")

        if item.get("security_reviewed") is not True:
            item_violations.append("security_not_reviewed")

        if not str(item.get("operating_requirements") or "").strip():
            item_violations.append("missing_operating_requirements")

        m_status = str(item.get("measurement_status") or "").strip()
        if m_status not in VALID_MEASUREMENT_STATUS:
            item_violations.append(f"invalid_measurement_status:{m_status or 'missing'}")
        elif m_status == "measured" and not str(item.get("evidence_uri") or "").strip():
            item_violations.append("measured_without_evidence_uri")

        if item_violations:
            for reason in item_violations:
                violations.append({"repo": repo, "reason": reason})
        else:
            valid += 1
            if m_status == "measured":
                measured_count += 1
            else:
                not_yet_measured_count += 1

    return OssAdoptionReport(
        total_candidates=total,
        valid_candidates=valid,
        measured_count=measured_count,
        not_yet_measured_count=not_yet_measured_count,
        violations=violations,
        passed=len(violations) == 0,
    )


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Audit OSS adoption registry against RULE FREE-OSS-FIRST.")
    parser.add_argument("--input", required=True, type=Path)
    args = parser.parse_args(argv)

    data = json.loads(args.input.read_text(encoding="utf-8"))
    candidates = data["candidates"] if isinstance(data, dict) and "candidates" in data else data
    report = audit_oss_registry(candidates)
    print(json.dumps(report.to_dict(), indent=2, ensure_ascii=False))
    return 0 if report.passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
