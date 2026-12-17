"""Deterministic PR path-overlap and domain-boundary guard (R-15).

Detects overlapping file paths across open PRs/branches without truncating file
lists (avoiding the 100-file truncation blind spot) and flags PRs that span
multiple write domains.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Mapping, Sequence

DOMAIN_PREFIXES: tuple[tuple[str, str], ...] = (
    ("apps/mobile/", "ios"),
    ("apps/landing/", "web_landing"),
    ("apps/anicca-aside/", "chrome_aside"),
    ("models/manager/api/", "manager_api"),
    ("models/manager/eval/", "manager_eval"),
    ("models/manager/release/", "manager_release"),
    ("models/manager/posttrain/", "manager_posttrain"),
    ("models/manager/simulation/", "manager_simulation"),
    ("pitch/", "pitch_ssot"),
    ("docs/superpowers/specs/", "specs"),
    (".github/", "ci_governance"),
    ("scripts/", "scripts"),
)


def classify_domain(path: str) -> str:
    norm = path.lstrip("./")
    if norm == "COMPANY.md":
        return "pitch_ssot"
    for prefix, domain in DOMAIN_PREFIXES:
        if norm.startswith(prefix):
            return domain
    return "other"


def analyze_pr_overlaps(
    pr_files: Mapping[str, Sequence[str]],
    *,
    max_overlap_ratio: float = 0.25,
    max_domains_per_pr: int = 2,
) -> dict[str, object]:
    """Analyze path overlaps across all PRs with zero file-count truncation."""
    normalized: dict[str, set[str]] = {}
    path_to_prs: dict[str, list[str]] = defaultdict(list)
    domains_by_pr: dict[str, list[str]] = {}

    for pr_id, files in sorted(pr_files.items()):
        unique_paths = {p.strip().lstrip("./") for p in files if isinstance(p, str) and p.strip()}
        normalized[pr_id] = unique_paths
        for p in sorted(unique_paths):
            path_to_prs[p].append(pr_id)
        domains_by_pr[pr_id] = sorted({classify_domain(p) for p in unique_paths})

    overlapping_prs: set[str] = set()
    shared_paths: dict[str, list[str]] = {}
    for path, prs in sorted(path_to_prs.items()):
        if len(prs) > 1:
            shared_paths[path] = prs
            overlapping_prs.update(prs)

    multi_domain_prs = {
        pr_id: doms
        for pr_id, doms in domains_by_pr.items()
        if len(doms) > max_domains_per_pr
    }
    total_prs = len(normalized)
    overlap_ratio = (len(overlapping_prs) / total_prs) if total_prs else 0.0

    blockers: list[str] = []
    if overlap_ratio > max_overlap_ratio:
        blockers.append(f"overlap_ratio_exceeded:{overlap_ratio:.4f}>{max_overlap_ratio:.4f}")
    if multi_domain_prs:
        blockers.append(f"multi_domain_prs:{len(multi_domain_prs)}")

    return {
        "total_prs": total_prs,
        "overlapping_pr_count": len(overlapping_prs),
        "overlap_ratio": round(overlap_ratio, 4),
        "shared_path_count": len(shared_paths),
        "shared_paths": shared_paths,
        "domains_by_pr": domains_by_pr,
        "multi_domain_prs": multi_domain_prs,
        "passes": len(blockers) == 0,
        "blockers": blockers,
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check cross-PR path overlaps (R-15).")
    parser.add_argument("manifest_json", type=Path, help="JSON mapping pr_id -> list of changed paths")
    parser.add_argument("--max-overlap-ratio", type=float, default=0.25)
    parser.add_argument("--max-domains-per-pr", type=int, default=2)
    parser.add_argument("--strict", action="store_true")
    args = parser.parse_args(argv)

    data = json.loads(args.manifest_json.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("Expected top-level JSON object mapping pr_id to file lists")
    report = analyze_pr_overlaps(
        data,
        max_overlap_ratio=args.max_overlap_ratio,
        max_domains_per_pr=args.max_domains_per_pr,
    )
    print(json.dumps(report, indent=2, sort_keys=True))
    if args.strict and not report["passes"]:
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
