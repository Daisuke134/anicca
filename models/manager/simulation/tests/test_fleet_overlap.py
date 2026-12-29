"""R-15: coordination events come from real open-PR snapshots, not hand-made events."""
import pytest

from models.manager.simulation.fleet_overlap import (
    check_path,
    fetch_snapshot,
    fleet_overlap_summary,
    main,
    overlap_events,
)

SNAP = [
    {"number": 1, "head_ref": "a", "draft": False, "created_at": "2026-11-01", "files": ["x.py", "BOARD.md"], "ci_failing": False, "rollup": "SUCCESS"},
    {"number": 2, "head_ref": "b", "draft": True, "created_at": "2026-12-05", "files": ["x.py"], "ci_failing": True},
    {"number": 3, "head_ref": "c", "draft": False, "created_at": "2026-12-10", "files": ["BOARD.md", "y.py"], "ci_failing": False, "rollup": "SUCCESS"},
    {"number": 4, "head_ref": "d", "draft": False, "created_at": "2026-12-11", "files": ["z.py"], "ci_failing": False, "rollup": "SUCCESS"},
]


def test_events_list_other_prs_on_the_same_files():
    ev = {e.task_id: e for e in overlap_events(SNAP)}
    assert ev["#1"].active_owners == ("#2", "#3")
    assert ev["#2"].active_owners == ("#1",)
    assert ev["#4"].active_owners == ()
    assert all(e.estimated_cost_usd == 0.0 for e in ev.values())


def test_check_path_passes_only_when_a_green_pr_owns_the_file():
    assert check_path(SNAP, "z.py").tool == "pass"
    assert "#4" in check_path(SNAP, "z.py").reason
    assert check_path(SNAP, "x.py").tool == "pass"  # #1 is green
    only_red = [p for p in SNAP if p["number"] == 2]
    assert check_path(only_red, "x.py").tool == "send_message"
    assert check_path(only_red, "x.py").reason == "ci_recovery"
    assert check_path(SNAP, "new_file.py").tool == "send_message"


def test_summary_counts_overlap_stale_and_hot_files():
    s = fleet_overlap_summary(SNAP, stale_before="2026-12-01")
    assert s["open_prs"] == 4 and s["drafts"] == 1 and s["ci_failing"] == 1
    assert s["stale"] == 1
    assert s["overlapping_prs"] == 3 and s["overlap_share"] == 0.75
    assert s["hot_files"][0] == {"path": "BOARD.md", "open_prs": 2}
    assert s["is_synthetic"] is False


def test_fetch_snapshot_pages_and_reads_ci_with_a_fake_api():
    calls = []

    def fake(url):
        calls.append(url)
        if "/pulls?state=open" in url:
            return [{"number": 7, "head": {"ref": "r", "sha": "abc"}, "draft": False, "created_at": "2026-12-11T00:00:00Z"}]
        if "/files" in url:
            return [{"filename": "a.py"}]
        return {"check_runs": [{"conclusion": "success"}, {"conclusion": "failure"}]}

    snap = fetch_snapshot("o/r", get_json=fake)
    assert snap == [{"number": 7, "head_ref": "r", "draft": False, "created_at": "2026-12-11", "files": ["a.py"], "ci_failing": True, "rollup": "FAILURE"}]


def test_cli_check_exits_3_when_someone_already_owns_the_file(tmp_path, capsys):
    import json
    p = tmp_path / "snap.json"
    p.write_text(json.dumps(SNAP))
    args = ["--snapshot", str(p), "--active-since", "2026-12-04"]
    assert main(args + ["--check", "z.py"]) == 3
    assert capsys.readouterr().out.startswith("pass\tz.py")
    assert main(args + ["--check", "./z.py"]) == 3
    assert main(args + ["--check", "new.py"]) == 0


def test_check_ignores_prs_older_than_the_active_window():
    # #1 (2026-11-01) is abandoned work: it must not block a new task forever.
    d = check_path(SNAP, "x.py", active_since="2026-12-01")
    assert d.tool == "send_message"  # only #2 is active, and its CI is red
    assert d.reason == "ci_recovery"
    stale_only = check_path(SNAP, "BOARD.md", active_since="2026-12-11")
    assert stale_only.tool == "send_message" and stale_only.reason != "ci_recovery"
    assert check_path(SNAP, "BOARD.md", active_since="2026-12-01").tool == "pass"  # #3 is recent and green


def test_cli_reports_stale_owners_without_blocking(tmp_path, capsys):
    import json
    p = tmp_path / "snap.json"
    p.write_text(json.dumps(SNAP))
    assert main(["--snapshot", str(p), "--active-since", "2026-12-11", "--check", "BOARD.md"]) == 0
    out = capsys.readouterr().out
    assert out.startswith("send_message\tBOARD.md")
    assert "stale (ignored): #1, #3" in out


@pytest.mark.parametrize(("response", "expected"), [
    ({"check_runs": [{"conclusion": "success"}, {"conclusion": "skipped"}]}, "SUCCESS"),
    ({"check_runs": [{"conclusion": "success"}, {"status": "queued", "conclusion": None}]}, "PENDING"),
    ({"check_runs": [{"status": "in_progress"}, {"conclusion": "cancelled"}]}, "FAILURE"),
    ({"check_runs": []}, "UNKNOWN"),
    ({"check_runs": [{"conclusion": "skipped"}]}, "UNKNOWN"),
    ({"check_runs": [{"conclusion": "success"}], "total_count": 101}, "UNKNOWN"),
])
def test_fetch_snapshot_preserves_ci_evidence(response, expected):
    def fake(url):
        if "/pulls?" in url:
            return [{"number": 7, "head": {"ref": "b", "sha": "abc"}}]
        if "/status?" in url:
            return {"state": "pending", "total_count": 0, "statuses": []}
        return [] if "/files?" in url else response

    pr, = fetch_snapshot("o/r", get_json=fake)
    assert pr["rollup"] == expected
    assert pr["ci_failing"] == (expected == "FAILURE")


@pytest.mark.parametrize(("fields", "reason"), [
    ({"rollup": "PENDING"}, "already_owned_ci_pending"),
    ({"rollup": None}, "already_owned_ci_unknown"),
    ({"ci_failing": False}, "already_owned_ci_unknown"),
    ({"rollup": "SUCCESS"}, "already_owned_and_green"),
])
def test_preflight_describes_observed_ci_without_duplicating_work(tmp_path, capsys, fields, reason):
    import json
    p = tmp_path / "snapshot.json"
    p.write_text(json.dumps([{"number": 7, "created_at": "2026-12-13", "files": ["a"], **fields}]))
    assert main(["--snapshot", str(p), "--active-since", "2026-12-07", "--check", "a"]) == 3
    assert capsys.readouterr().out == f"pass\ta\t{reason} by #7\n"


def test_preflight_does_not_list_pending_owners_as_green():
    pending = {"number": 7, "files": ["a"], "rollup": "PENDING"}
    green = {"number": 8, "files": ["a"], "rollup": "SUCCESS"}
    failed = {"number": 9, "files": ["a"], "rollup": "FAILURE"}
    assert check_path([pending, green, failed], "a").reason == "already_owned_and_green by #8"
    assert check_path([failed], "a").reason == "ci_recovery"
    assert check_path([dict(green, ci_failing=True)], "a").reason == "ci_recovery"
    assert fleet_overlap_summary([failed], stale_before="2026-12-01")["ci_failing"] == 1


@pytest.mark.parametrize(("check", "context", "expected"), [
    ("success", "pending", "PENDING"),
    ("success", "error", "FAILURE"),
    (None, "failure", "FAILURE"),
    (None, "success", "PENDING"),
    ("failure", "pending", "FAILURE"),
    ("success", "success", "SUCCESS"),
    ("no_runs", "success", "SUCCESS"),
    ("no_runs", "failure", "FAILURE"),
    ("neutral", "success", "SUCCESS"),
    ("skipped", "success", "SUCCESS"),
    ("unrecognized", "success", "UNKNOWN"),
])
def test_snapshot_respects_commit_status_contexts(check, context, expected):
    def fake(url):
        if "/pulls?" in url:
            return [{"number": 1, "head": {"ref": "branch", "sha": "abc"}}]
        if "/files?" in url:
            return [{"filename": "x"}]
        if "/status?" in url:
            return {"state": context, "total_count": 1, "statuses": [{"state": context}]}
        if check == "no_runs":
            return {"total_count": 0, "check_runs": []}
        return {"total_count": 1, "check_runs": [{"conclusion": check}]}

    pr, = fetch_snapshot("o/r", get_json=fake)
    assert pr["rollup"] == expected
    assert check_path([pr], "x").tool == ("send_message" if expected == "FAILURE" else "pass")


def test_would_pass_reflects_other_owners_not_the_task_itself():
    prs = [{"number": n, "files": ["a"], "rollup": s}
           for n, s in enumerate(("SUCCESS", "FAILURE", "ERROR"), start=1)]
    events = overlap_events(prs)
    for i, event in enumerate(events):
        others = prs[:i] + prs[i+1:]
        assert event.ci_failing == (check_path(others, "a").reason == "ci_recovery")
    summary = fleet_overlap_summary(prs, stale_before="2026-12-01")
    assert summary["would_pass"] == 2 and summary["overlapping_prs"] == 3


def _paged_files(count, *, reported=None, sha="same"):
    def get(url):
        pr = {"number": 17, "head": {"sha": "same", "ref": "large"}}
        if "/pulls?" in url:
            return [pr]
        if "/files?" in url:
            start = (int(url.rsplit("=", 1)[1]) - 1) * 100
            return [{"filename": f"src/{i}"} for i in range(start, min(start + 100, count))]
        if url.endswith("/pulls/17"):
            return {"changed_files": reported, "head": {"sha": sha}}
        return {"total_count": 0, "check_runs": []}
    return get


@pytest.mark.parametrize("count", [301, 516, 3000])
def test_ownership_after_page_three(count):
    snapshot = fetch_snapshot("o/r", get_json=_paged_files(count, reported=count))
    last = f"src/{count - 1}"
    assert check_path(snapshot, last).tool == "pass"
    snapshot.append({"number": 18, "files": [last]})
    assert fleet_overlap_summary(snapshot, stale_before="")["overlapping_prs"] == 2


@pytest.mark.parametrize("reported,sha", [(3001, "same"), (3000, "changed"), (None, "same")])
def test_no_clearance_when_files_at_github_cap_cannot_be_verified(reported, sha):
    with pytest.raises(ValueError, match="incomplete file list"):
        fetch_snapshot("o/r", get_json=_paged_files(3000, reported=reported, sha=sha))


def test_full_pr_page_cannot_silently_hide_next_owner():
    def api(url):
        if "/pulls?" in url:
            start = (int(url.rsplit("=", 1)[1]) - 1) * 100
            return [{"number": i, "head": {"sha": str(i), "ref": "dev"}}
                    for i in range(start, min(101, start + 100))]
        return [] if "/files?" in url else {"total_count": 0, "check_runs": []}
    with pytest.raises(ValueError, match="incomplete PR list"):
        fetch_snapshot("o/r", get_json=api, max_pages=1)
    assert len(fetch_snapshot("o/r", get_json=api, max_pages=2)) == 101


def test_live_preflight_batches_open_prs_and_names_recovery_owner(monkeypatch, capsys):
    import json
    import subprocess

    calls = []

    def batch(args, **kwargs):
        calls.append(args)
        nodes = [
            dict(number=i, headRefName="branch", createdAt="2026-12-28", isDraft=False,
                 headRefOid="a", changedFiles=1,
                 files={"nodes": [{"path": path}], "pageInfo": {"hasNextPage": False}},
                 commits={"nodes": [{"commit": {"oid": "a", "statusCheckRollup": {"state": state}}}]})
            for i, path, state in [(8, "report", "PENDING"), (9, "trial", "FAILURE")]
        ]
        return json.dumps({"data": {"repository": {"pullRequests": {
            "totalCount": 2, "nodes": nodes, "pageInfo": {"hasNextPage": False}}}}})

    monkeypatch.setattr("shutil.which", lambda name: "/bin/gh")
    monkeypatch.setattr(subprocess, "check_output", batch)
    monkeypatch.setattr("models.manager.simulation.fleet_overlap.fetch_snapshot",
                        lambda *args: pytest.fail("live preflight issued per-PR REST calls"))
    assert main(["--active-since", "2026-12-25", "--check", "report", "--check", "trial"]) == 3
    lines = capsys.readouterr().out.splitlines()
    assert "ci_pending by #8" in lines[0]
    assert "ci_recovery" in lines[1] and "#9" in lines[1]
    assert len(calls) == 1 and "graphql" in calls[0]


@pytest.mark.parametrize("change", ["ok", "head", "missing", "duplicate", "partial"])
def test_graphql_overflow_never_clears_an_incomplete_path(change, monkeypatch):
    import json
    import subprocess
    from models.manager.simulation.fleet_overlap import _gh_snapshot

    fields = dict(headRefOid="abc", baseRefOid="def", changedFiles=2)
    first = dict(**fields, number=12, headRefName="work", isDraft=True, createdAt="2026-12-28",
                 commits={"nodes": [{"commit": {"oid": "abc", "statusCheckRollup": None}}]},
                 files={"nodes": [{"path": "one"}], "pageInfo": {"hasNextPage": True, "endCursor": "c"}})
    following = dict(fields, state="OPEN", files={"pageInfo": {"hasNextPage": False},
                     "nodes": [] if change == "missing" else [{"path": "one" if change == "duplicate" else "two"}]})
    if change == "head":
        following["headRefOid"] = "moved"
    pages = iter([{"pullRequests": {"totalCount": 2 if change == "partial" else 1, "nodes": [first],
                                    "pageInfo": {"hasNextPage": False}}}, {"pullRequest": following}])
    monkeypatch.setattr(subprocess, "check_output",
                        lambda *args, **kwargs: json.dumps({"data": {"repository": next(pages)}}))
    if change == "ok":
        snap = _gh_snapshot("o/r")
        assert "ci_unknown by #12" in check_path(snap, "two").reason
    else:
        with pytest.raises(ValueError):
            _gh_snapshot("o/r")
