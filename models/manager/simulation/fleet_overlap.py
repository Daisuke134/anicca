"""R-15: apply the send_message/pass coordination rule to the real open-PR fleet.

`agent_fleet_coordinator.decide_fleet_coordination` passes when another agent
already owns a path and no CI failure is known. The preflight distinguishes
confirmed success from pending or unavailable check results.
This module builds its events from a snapshot of open pull requests (files
touched + CI state), so an agent can ask "is someone already on this file?"
before starting, and the team can see how much open work overlaps.

Live --check uses authenticated gh GraphQL batches when gh is installed.
Run it before branching and again before opening a PR. A partial or changing
page must not clear a path. Exit 3 hands an active path back to an existing
PR. On CI failure, send_message names the PR to help recover; coordinate in
the current company chat before duplicating its changes. This is advisory:
no PR, check, branch or chat message is modified.

Best practice followed: DORA's trunk-based development capability
(https://dora.dev/capabilities/trunk-based-development/): "Have three or fewer
active branches", "Merge branches to trunk at least once a day". Checking for
in-flight work on the same files before starting keeps branches short and
avoids the merge conflicts that long-lived overlapping branches cause. No
dollar cost is invented: the snapshot has no cost data, so events carry 0.0
and the summary reports counts.

Snapshot format (JSON list), one object per open PR:
    {"number": 9800, "head_ref": "...", "draft": false,
     "created_at": "2026-12-11", "files": ["path", ...], "ci_failing": false,
     "rollup": "SUCCESS"}
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import shutil
import subprocess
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


def _check_rollup(response: Mapping, *, context_success: bool = False) -> str:
    """Summarize REST check runs without inferring success from silence."""
    runs = response.get("check_runs", [])
    conclusions = {run.get("conclusion") for run in runs}
    if conclusions.intersection(FAILING_CONCLUSIONS):
        return "FAILURE"
    if any(
        run.get("status") in {"queued", "in_progress", "waiting", "pending", "requested"}
        or ("conclusion" in run and run["conclusion"] is None)
        for run in runs
    ):
        return "PENDING"
    if len(runs) < response.get("total_count", 0):
        return "UNKNOWN"
    if (context_success or "success" in conclusions) and conclusions <= {"success", "neutral", "skipped"}:
        return "SUCCESS"
    return "UNKNOWN"


def _head_rollup(commit_url: str, get_json: Callable[[str], object]) -> str:
    checks = get_json(f"{commit_url}/check-runs?per_page=100")
    rollup = _check_rollup(checks)
    if rollup == "FAILURE":
        return rollup
    # GitHub reports commit status contexts separately from check runs.
    # A commit with no contexts has a synthetic "pending" combined state.
    combined = get_json(f"{commit_url}/status?per_page=1")
    if combined.get("total_count") == 0:
        return rollup
    state = combined.get("state")
    if state in ("failure", "error"):
        return "FAILURE"
    if state == "pending" or rollup == "PENDING":
        return "PENDING"
    if state != "success":
        return "UNKNOWN"
    return _check_rollup(checks, context_success=True)


def _ci_state(pr: Mapping) -> str:
    """Accept GitHub rollups and legacy snapshots with only ci_failing."""
    state = pr.get("rollup")
    if pr.get("ci_failing") or state in ("FAILURE", "ERROR"):
        return "FAILURE"
    if state in ("PENDING", "EXPECTED"):
        return "PENDING"
    return "SUCCESS" if state == "SUCCESS" else "UNKNOWN"


def _owners_by_file(snapshot: Sequence[Mapping]) -> dict[str, list[int]]:
    owners: dict[str, list[int]] = defaultdict(list)
    for pr in snapshot:
        for path in pr.get("files", ()):
            owners[path].append(int(pr["number"]))
    return owners


def overlap_events(snapshot: Sequence[Mapping]) -> list[FleetTaskEvent]:
    """One event per open PR; owners are the other open PRs sharing any file."""
    owners = _owners_by_file(snapshot)
    failing = {int(pr["number"]) for pr in snapshot if _ci_state(pr) == "FAILURE"}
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
                ci_failing=bool(others) and others <= failing,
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
    """Before starting work on `path`: pass for an active owner without a known failure.

    PRs created before `active_since` (YYYY-MM-DD) are not active work: DORA's
    trunk-based development has branches live hours and merge at least daily,
    so a PR left open for a week no longer owns the file and must not block new
    work forever. They are reported as stale, not counted as owners.
    """
    touching = [pr for pr in snapshot if path in pr.get("files", ())]
    if active_since:
        touching = [pr for pr in touching if str(pr.get("created_at", "")) >= active_since]
    owners: dict[str, list[str]] = defaultdict(list)
    for pr in touching:
        owners[_ci_state(pr)].append(f"#{pr['number']}")
    # Name only owners whose checks support the displayed reason.
    state = next((key for key in ("SUCCESS", "PENDING", "UNKNOWN") if key in owners), "FAILURE")
    event = FleetTaskEvent(
        task_id=task_id,
        target_path=path,
        active_owners=tuple(owners[state]),
        ci_failing=bool(touching) and state == "FAILURE",
        estimated_cost_usd=0.0,
    )
    decision = decide_fleet_coordination(event)
    if decision.tool == "pass":
        reason = decision.reason if state == "SUCCESS" else f"already_owned_ci_{state.lower()}"
        reason = f"{reason} by {', '.join(event.active_owners)}"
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
        "ci_failing": sum(_ci_state(pr) == "FAILURE" for pr in snapshot),
        "stale": sum(str(pr.get("created_at", "")) < stale_before for pr in snapshot),
        "stale_before": stale_before,
        "overlapping_prs": len(overlapping),
        "overlap_share": round(len(overlapping) / len(snapshot), 4) if snapshot else 0.0,
        "would_pass": sum(d.tool == "pass" for d in decisions),
        "hot_files": [{"path": p, "open_prs": n} for p, n in hot[:top_n]],
        "is_synthetic": False,
    }


def _github_get_json(url: str):
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json"})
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
    else:
        if max_pages < 1 or get_json(f"{api}/pulls?state=open&per_page=100&page={max_pages + 1}"):
            raise ValueError("incomplete PR list at page limit")
    snapshot = []
    for pr in prs:
        files: list[str] = []
        url = f"{api}/pulls/{pr['number']}"
        # GitHub lists up to 3,000 files. A full final page is ambiguous.
        for page in range(1, 31):
            batch = get_json(f"{url}/files?per_page=100&page={page}")
            files.extend(f["filename"] for f in batch)
            if len(batch) < 100:
                break
        else:
            detail = get_json(url)
            if (detail.get("changed_files") != len(files)
                    or detail.get("head", {}).get("sha") != pr["head"]["sha"]):
                raise ValueError(f"incomplete file list for PR #{pr['number']}")
        rollup = _head_rollup(f"{api}/commits/{pr['head']['sha']}", get_json)
        snapshot.append({
            "number": pr["number"],
            "head_ref": pr["head"]["ref"],
            "draft": bool(pr.get("draft")),
            "created_at": str(pr.get("created_at", ""))[:10],
            "files": files,
            "ci_failing": rollup == "FAILURE",
            "rollup": rollup,
        })
    return snapshot


_OPEN = """
query($owner:String!, $name:String!, $cursor:String){
 repository(owner:$owner, name:$name){
  pullRequests(states:OPEN, first:40, orderBy:{field:CREATED_AT,direction:DESC}, after:$cursor){
   totalCount pageInfo{hasNextPage endCursor}
   nodes{
    number headRefName headRefOid baseRefOid createdAt isDraft changedFiles
    files(first:100){nodes{path} pageInfo{hasNextPage endCursor}}
    commits(last:1){nodes{commit{oid statusCheckRollup{state}}}}
   }
  }
 }
}
"""

_MORE_FILES = """
query($owner:String!, $name:String!, $number:Int!, $cursor:String!){
 repository(owner:$owner, name:$name){
  pullRequest(number:$number){
   state headRefOid baseRefOid changedFiles
   files(first:100,after:$cursor){nodes{path} pageInfo{hasNextPage endCursor}}
  }
 }
}
"""


def _gh_pages(repo: str, pr: Mapping | None = None):
    owner, name = repo.split("/")
    args = ["gh", "api", "graphql", "-f", f"owner={owner}", "-f", f"name={name}"]
    if pr:
        args.extend(["-F", f"number={pr['number']}"])
    args.extend(["-f", "query=" + (_MORE_FILES if pr else _OPEN)])
    cursors = set()
    page = pr["files"] if pr else None
    while True:
        cursor = []
        if page is not None:
            if not page["pageInfo"]["hasNextPage"]:
                return
            end = page["pageInfo"]["endCursor"]
            if not end or end in cursors:
                raise ValueError("invalid page cursor")
            cursors.add(end)
            cursor = ["-f", f"cursor={end}"]
        result = json.loads(subprocess.check_output(args + cursor, timeout=60))
        if result.get("errors"):
            raise ValueError("incomplete GraphQL response")
        data = result["data"]["repository"]
        if pr:
            row = data["pullRequest"]
            if row["state"] != "OPEN" or any(row[k] != pr[k] for k in ("headRefOid", "baseRefOid", "changedFiles")):
                raise ValueError(f"PR changed during check: #{pr['number']}")
            page = row["files"]
        else:
            page = data["pullRequests"]
        yield page


def _gh_snapshot(repo: str) -> list[dict]:
    """Validate the open set before reading overflow file pages."""
    prs, total = [], None
    for page in _gh_pages(repo):
        if total is not None and total != page["totalCount"]:
            raise ValueError("open PR count changed during check")
        total = page["totalCount"]
        prs.extend(page["nodes"])
    if len(prs) != total or len({pr["number"] for pr in prs}) != total:
        raise ValueError("incomplete PR list")

    snapshot = []
    for pr in prs:
        paths = [node["path"] for node in pr["files"]["nodes"]]
        for page in _gh_pages(repo, pr):
            paths.extend(node["path"] for node in page["nodes"])
        commit = pr["commits"]["nodes"][0]["commit"]
        if (not pr["headRefOid"] or commit["oid"] != pr["headRefOid"]
                or len(paths) != pr["changedFiles"] or len(set(paths)) != len(paths)):
            raise ValueError(f"incomplete snapshot for PR #{pr['number']}")
        state = (commit["statusCheckRollup"] or {}).get("state", "UNKNOWN")
        snapshot.append(dict(number=pr["number"], head_ref=pr["headRefName"], draft=pr["isDraft"],
                             created_at=pr["createdAt"][:10], files=paths, rollup=state,
                             ci_failing=state in ("FAILURE", "ERROR")))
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

    if args.snapshot:
        snapshot = json.loads(args.snapshot.read_text())
    elif args.check and shutil.which("gh"):
        snapshot = _gh_snapshot(args.repo)
    else:
        snapshot = fetch_snapshot(args.repo)
    if args.save_snapshot:
        args.save_snapshot.write_text(json.dumps(snapshot) + "\n")
    if args.check:
        busy = False
        for path in args.check:
            path = Path(path).as_posix()
            d = check_path(snapshot, path, active_since=active_since)
            busy = busy or d.tool == "pass"
            stale = stale_owners(snapshot, path, active_since=active_since)
            note = f"\tstale (ignored): {', '.join(f'#{n}' for n in stale)}" if stale else ""
            if d.reason == "ci_recovery":
                recovery = [f"#{pr['number']}" for pr in snapshot
                            if path in pr["files"] and str(pr.get("created_at", "")) >= active_since]
                note = f" with {', '.join(recovery)}" + note
            print(f"{d.tool}\t{path}\t{d.reason}{note}")
        return 3 if busy else 0
    print(json.dumps(fleet_overlap_summary(snapshot, stale_before=args.stale_before), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
