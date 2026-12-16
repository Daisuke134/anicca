"""R-15: apply the send_message/pass coordination rule to the real open-PR fleet.

`agent_fleet_coordinator.decide_fleet_coordination` passes when another agent
already owns a path and its CI is green. Until now nothing fed it real data.
This module builds its events from a snapshot of open pull requests (files
touched + CI state), so an agent can ask "is someone already on this file?"
before starting, and the team can see how much open work overlaps.

Best practice followed: DORA's trunk-based development capability
(https://dora.dev/capabilities/trunk-based-development/): "Have three or fewer
active branches", "Merge branches to trunk at least once a day". Checking for
in-flight work on the same files before starting keeps branches short and
avoids the merge conflicts that long-lived overlapping branches cause. No
dollar cost is invented: the snapshot has no cost data, so events carry 0.0
and the summary reports counts.

Snapshot format (JSON list), one object per open PR:
    {"number": 9800, "head_ref": "...", "draft": false,
     "created_at": "2026-12-11", "files": ["path", ...], "ci_failing": false}
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import urllib.request
from collections import defaultdict
from pathlib import Path
from typing import Callable, Mapping, Sequence

from models.manager.simulation.agent_fleet_coordinator import (
    CoordinationDecision,
    FleetTaskEvent,
    decide_fleet_coordination,
)

FAILING_CONCLUSIONS = ("failure", "timed_out", "cancelled", "action_required")


def _owners_by_file(snapshot: Sequence[Mapping]) -> dict[str, list[int]]:
    owners: dict[str, list[int]] = defaultdict(list)
    for pr in snapshot:
        for path in pr.get("files", ()):
            owners[path].append(int(pr["number"]))
    return owners


def overlap_events(snapshot: Sequence[Mapping]) -> list[FleetTaskEvent]:
    """One event per open PR; owners are the other open PRs sharing any file."""
    owners = _owners_by_file(snapshot)
    events = []
    for pr in snapshot:
        num = int(pr["number"])
        others: set[int] = set()
        hottest, hottest_n = "", 0
        for path in pr.get("files", ()):
            sharing = [n for n in owners[path] if n != num]
            others.update(sharing)
            if len(sharing) > hottest_n:
                hottest, hottest_n = path, len(sharing)
        events.append(
            FleetTaskEvent(
                task_id=f"#{num}",
                target_path=hottest,
                active_owners=tuple(f"#{n}" for n in sorted(others)),
                ci_failing=bool(pr.get("ci_failing")),
                estimated_cost_usd=0.0,
            )
        )
    return events


def check_path(
    snapshot: Sequence[Mapping],
    path: str,
    *,
    task_id: str = "new-task",
    active_since: str | None = None,
) -> CoordinationDecision:
    """Before starting work on `path`: pass if an open PR with green CI already touches it.

    PRs created before `active_since` (YYYY-MM-DD) are not active work: DORA's
    trunk-based development has branches live hours and merge at least daily,
    so a PR left open for a week no longer owns the file and must not block new
    work forever. They are reported as stale, not counted as owners.
    """
    touching = [pr for pr in snapshot if path in pr.get("files", ())]
    if active_since:
        touching = [pr for pr in touching if str(pr.get("created_at", "")) >= active_since]
    green_owners = tuple(f"#{pr['number']}" for pr in touching if not pr.get("ci_failing"))
    event = FleetTaskEvent(
        task_id=task_id,
        target_path=path,
        active_owners=green_owners or tuple(f"#{pr['number']}" for pr in touching),
        ci_failing=bool(touching) and not green_owners,
        estimated_cost_usd=0.0,
    )
    decision = decide_fleet_coordination(event)
    if decision.tool == "pass":
        reason = f"already_owned_and_green by {', '.join(green_owners)}"
        return CoordinationDecision(decision.task_id, decision.tool, reason, decision.cost_saved_usd)
    return decision


def stale_owners(snapshot: Sequence[Mapping], path: str, *, active_since: str) -> list[int]:
    return sorted(
        int(pr["number"])
        for pr in snapshot
        if path in pr.get("files", ()) and str(pr.get("created_at", "")) < active_since
    )


def fleet_overlap_summary(snapshot: Sequence[Mapping], *, stale_before: str, top_n: int = 10) -> dict:
    owners = _owners_by_file(snapshot)
    events = overlap_events(snapshot)
    decisions = [decide_fleet_coordination(e) for e in events]
    overlapping = [e for e in events if e.active_owners]
    hot = sorted(((p, len(n)) for p, n in owners.items() if len(n) > 1), key=lambda kv: (-kv[1], kv[0]))
    return {
        "open_prs": len(snapshot),
        "drafts": sum(bool(pr.get("draft")) for pr in snapshot),
        "ci_failing": sum(bool(pr.get("ci_failing")) for pr in snapshot),
        "stale": sum(str(pr.get("created_at", "")) < stale_before for pr in snapshot),
        "stale_before": stale_before,
        "overlapping_prs": len(overlapping),
        "overlap_share": round(len(overlapping) / len(snapshot), 4) if snapshot else 0.0,
        "would_pass": sum(d.tool == "pass" for d in decisions),
        "hot_files": [{"path": p, "open_prs": n} for p, n in hot[:top_n]],
        "is_synthetic": False,
    }


def evaluate_r15_progress(previous_summary: Mapping, current_summary: Mapping) -> dict:
    """Fail-closed R-15 ratchet: passes only when both open_prs and overlap_share strictly fall."""
    blockers: list[str] = []
    if previous_summary.get("is_synthetic") is not False or current_summary.get("is_synthetic") is not False:
        blockers.append("synthetic_summary_disallowed")

    prev_open = int(previous_summary["open_prs"])
    curr_open = int(current_summary["open_prs"])
    prev_overlap = float(previous_summary["overlap_share"])
    curr_overlap = float(current_summary["overlap_share"])

    if curr_open >= prev_open:
        blockers.append(f"open_prs_not_falling:{prev_open}->{curr_open}")
    if curr_overlap >= prev_overlap:
        blockers.append(f"overlap_share_not_falling:{prev_overlap:.4f}->{curr_overlap:.4f}")

    return {
        "passes": not blockers,
        "blockers": blockers,
        "open_prs_delta": curr_open - prev_open,
        "overlap_share_delta": round(curr_overlap - prev_overlap, 4),
    }


def stale_pr_cleanup_plan(
    snapshot: Sequence[Mapping],
    *,
    stale_before: str,
    max_close: int = 50,
) -> list[dict]:
    """Deterministically rank stale PRs safest to close first (draft + failing + overlapping + oldest)."""
    if max_close <= 0:
        return []
    owners = _owners_by_file(snapshot)
    candidates: list[dict] = []
    for pr in snapshot:
        created = str(pr.get("created_at", ""))
        if not created or created >= stale_before:
            continue
        num = int(pr["number"])
        files = list(pr.get("files", ()))
        overlaps = any(len(owners[p]) > 1 for p in files)
        draft = bool(pr.get("draft"))
        failing = bool(pr.get("ci_failing"))
        candidates.append({
            "number": num,
            "head_ref": str(pr.get("head_ref", "")),
            "created_at": created,
            "draft": draft,
            "ci_failing": failing,
            "overlaps": overlaps,
        })
    candidates.sort(
        key=lambda c: (
            not c["draft"],
            not c["ci_failing"],
            not c["overlaps"],
            c["created_at"],
            c["number"],
        )
    )
    return candidates[:max_close]


def _github_get_json(url: str):
    req = urllib.request.Request(
        url,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "anicca-fleet-overlap/1.0",
        },
    )
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=30) as resp:  # noqa: S310 - fixed api.github.com host
        return json.load(resp)


def fetch_snapshot(repo: str, *, get_json: Callable[[str], object] = _github_get_json, max_pages: int = 10) -> list[dict]:
    """Snapshot every open PR of `repo` (owner/name) with its files and CI state."""
    api = f"https://api.github.com/repos/{repo}"
    prs: list[dict] = []
    for page in range(1, max_pages + 1):
        batch = get_json(f"{api}/pulls?state=open&per_page=100&page={page}")
        prs.extend(batch)
        if len(batch) < 100:
            break
    snapshot = []
    for pr in prs:
        files: list[str] = []
        for page in range(1, 4):
            batch = get_json(f"{api}/pulls/{pr['number']}/files?per_page=100&page={page}")
            files.extend(f["filename"] for f in batch)
            if len(batch) < 100:
                break
        runs = get_json(f"{api}/commits/{pr['head']['sha']}/check-runs?per_page=100").get("check_runs", [])
        snapshot.append({
            "number": pr["number"],
            "head_ref": pr["head"]["ref"],
            "draft": bool(pr.get("draft")),
            "created_at": str(pr.get("created_at", ""))[:10],
            "files": files,
            "ci_failing": any(r.get("conclusion") in FAILING_CONCLUSIONS for r in runs),
        })
    return snapshot


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="R-15 open-PR overlap check (send_message / pass).")
    parser.add_argument("--snapshot", type=Path, help="Snapshot JSON; fetched from GitHub when omitted.")
    parser.add_argument("--repo", default="Daisuke134/anicca")
    parser.add_argument("--save-snapshot", type=Path)
    parser.add_argument("--check", action="append", default=[], help="File path you are about to change.")
    parser.add_argument("--stale-before", default="2026-12-01")
    parser.add_argument(
        "--active-days",
        type=int,
        default=7,
        help="--check counts only PRs opened in the last N days as owners (default 7).",
    )
    parser.add_argument("--active-since", help="YYYY-MM-DD; overrides --active-days.")
    args = parser.parse_args(argv)
    active_since = args.active_since or (
        _dt.datetime.now(_dt.timezone.utc).date() - _dt.timedelta(days=args.active_days)
    ).isoformat()

    snapshot = json.loads(args.snapshot.read_text()) if args.snapshot else fetch_snapshot(args.repo)
    if args.save_snapshot:
        args.save_snapshot.write_text(json.dumps(snapshot) + "\n")
    if args.check:
        busy = False
        for path in args.check:
            d = check_path(snapshot, path, active_since=active_since)
            busy = busy or d.tool == "pass"
            stale = stale_owners(snapshot, path, active_since=active_since)
            note = f"\tstale (ignored): {', '.join(f'#{n}' for n in stale)}" if stale else ""
            print(f"{d.tool}\t{path}\t{d.reason}{note}")
        return 3 if busy else 0
    print(json.dumps(fleet_overlap_summary(snapshot, stale_before=args.stale_before), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
