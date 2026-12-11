"""R-15: coordination events come from real open-PR snapshots, not hand-made events."""
from models.manager.simulation.fleet_overlap import (
    check_path,
    fetch_snapshot,
    fleet_overlap_summary,
    main,
    overlap_events,
)

SNAP = [
    {"number": 1, "head_ref": "a", "draft": False, "created_at": "2026-11-01", "files": ["x.py", "BOARD.md"], "ci_failing": False},
    {"number": 2, "head_ref": "b", "draft": True, "created_at": "2026-12-05", "files": ["x.py"], "ci_failing": True},
    {"number": 3, "head_ref": "c", "draft": False, "created_at": "2026-12-10", "files": ["BOARD.md", "y.py"], "ci_failing": False},
    {"number": 4, "head_ref": "d", "draft": False, "created_at": "2026-12-11", "files": ["z.py"], "ci_failing": False},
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
    assert snap == [{"number": 7, "head_ref": "r", "draft": False, "created_at": "2026-12-11", "files": ["a.py"], "ci_failing": True}]


def test_cli_check_exits_3_when_someone_already_owns_the_file(tmp_path, capsys):
    import json
    p = tmp_path / "snap.json"
    p.write_text(json.dumps(SNAP))
    args = ["--snapshot", str(p), "--active-since", "2026-12-04"]
    assert main(args + ["--check", "z.py"]) == 3
    assert capsys.readouterr().out.startswith("pass\tz.py")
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
