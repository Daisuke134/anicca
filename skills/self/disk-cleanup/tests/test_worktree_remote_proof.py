"""Isolated synthetic Git fixtures for worktree retirement proof and mode gates.

Regression for the PR #10363 independent review:
- unset and unknown LIFE_MANAGER_DISK_WORKTREE_MODE stop discovery and sweep
- HEAD, the tracking ref, and the fresh remote branch must be the same commit
- a deleted or moved remote branch is rejected even when HEAD is a main ancestor or the
  content is already in main
All repositories are disposable fixtures under pytest's tmp_path.
"""

from __future__ import annotations

import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import disk_cleanup as MODULE  # noqa: E402


def _git(cwd: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(cwd), *args], check=True, capture_output=True, text=True
    ).stdout.strip()


def _fixture(tmp_path: Path) -> tuple[Path, Path, Path]:
    home = tmp_path / "home"
    repo = home / "Projects" / "life-manager-main"
    bare = tmp_path / "remote.git"
    repo.mkdir(parents=True)
    subprocess.run(
        ["git", "init", "--bare", "--initial-branch=main", str(bare)],
        check=True, capture_output=True, text=True,
    )
    subprocess.run(
        ["git", "init", "--initial-branch=main", str(repo)],
        check=True, capture_output=True, text=True,
    )
    _git(repo, "config", "user.name", "Disk Cleanup Test")
    _git(repo, "config", "user.email", "disk-cleanup-test@example.invalid")
    (repo / "README.md").write_text("base\n")
    _git(repo, "add", "README.md")
    _git(repo, "commit", "-m", "base")
    _git(repo, "remote", "add", "origin", str(bare))
    _git(repo, "push", "-u", "origin", "main")
    (repo / ".worktrees").mkdir()
    return home, repo, bare


def _governor(home: Path) -> MODULE.HostDiskGovernor:
    return MODULE.HostDiskGovernor(
        home=home, state_dir=home / "state",
        lsof=lambda _path: "confirmed-closed", usage=lambda: (0, 1),
    )


def _branch_worktree(repo: Path, name: str) -> Path:
    path = repo / ".worktrees" / name
    _git(repo, "worktree", "add", "-b", name, str(path), "main")
    _git(path, "config", "user.name", "Disk Cleanup Test")
    _git(path, "config", "user.email", "disk-cleanup-test@example.invalid")
    (path / f"{name}.txt").write_text(f"{name} work\n")
    _git(path, "add", f"{name}.txt")
    _git(path, "commit", "-m", f"{name} commit")
    _git(path, "push", "-u", "origin", name)
    return path


def _make_old(path: Path) -> None:
    old = time.time() - MODULE.PUSHED_WORKTREE_MIN_AGE_SECONDS - 600
    os.utime(path, (old, old))


def _is_ancestor(repository: Path, head: str, remote_head: str) -> bool:
    return subprocess.run(
        ["git", "-C", str(repository), "merge-base", "--is-ancestor", head, remote_head],
        capture_output=True, text=True, check=False,
    ).returncode == 0


def _zombie_paths(governor: MODULE.HostDiskGovernor) -> list[Path]:
    return [
        Path(item["path"]) for item in governor.discover_candidates()
        if item.get("owner") == "zombie-worktree"
    ]


@pytest.mark.parametrize("mode", [None, "", "unknown", "disabled", "ENABLED"])
def test_only_exact_enabled_allows_discovery_and_sweep(tmp_path, monkeypatch, mode) -> None:
    home, repo, _bare = _fixture(tmp_path)
    if mode is None:
        monkeypatch.delenv(MODULE.WORKTREE_MODE_ENV, raising=False)
    else:
        monkeypatch.setenv(MODULE.WORKTREE_MODE_ENV, mode)
    detached = repo / ".worktrees" / "detached-main"
    _git(repo, "worktree", "add", "--detach", str(detached), "main")
    governor = _governor(home)
    assert _zombie_paths(governor) == []
    candidate = {
        "path": detached, "class": "regenerable_output",
        "owner": "zombie-worktree", "discovery": "allowlisted",
    }
    result = governor.sweep([candidate], write_receipt=False)
    assert detached.exists()
    assert result["preserved_reasons"] == {"worktree_cleanup_disabled": 1}


def test_explicit_enabled_discovers_and_retires_exact_worktree(tmp_path, monkeypatch) -> None:
    home, repo, _bare = _fixture(tmp_path)
    monkeypatch.setenv(MODULE.WORKTREE_MODE_ENV, "enabled")
    worktree = _branch_worktree(repo, "merged")
    _git(repo, "merge", "--ff-only", "merged")
    _git(repo, "push", "origin", "main")
    governor = _governor(home)
    candidates = [
        item for item in governor.discover_candidates()
        if item.get("owner") == "zombie-worktree"
    ]
    assert [Path(item["path"]) for item in candidates] == [worktree]
    result = governor.sweep(candidates, write_receipt=False)
    assert result["worktrees_retired"] == 1
    assert not worktree.exists()


def test_pushed_and_stale_requires_exact_head_upstream_and_fresh_remote(tmp_path) -> None:
    home, repo, _bare = _fixture(tmp_path)
    worktree = _branch_worktree(repo, "topic")
    _make_old(worktree)
    head = _git(worktree, "rev-parse", "HEAD")
    assert MODULE._exact_upstream_head(worktree) == head
    assert MODULE._pushed_and_stale(worktree) is True
    assert _governor(home)._worktree_identity(worktree) is not None


def test_pushed_and_stale_rejects_head_behind_upstream(tmp_path) -> None:
    home, repo, _bare = _fixture(tmp_path)
    worktree = _branch_worktree(repo, "topic")
    _make_old(worktree)
    upstream = _git(worktree, "rev-parse", "@{upstream}")
    _git(worktree, "reset", "--hard", "HEAD~1")
    assert _git(worktree, "rev-parse", "@{upstream}") == upstream
    assert MODULE._pushed_and_stale(worktree) is False
    assert _governor(home)._worktree_identity(worktree) is None


def test_pushed_and_stale_rejects_stale_tracking_ref(tmp_path) -> None:
    home, repo, _bare = _fixture(tmp_path)
    worktree = _branch_worktree(repo, "topic")
    first = _git(worktree, "rev-parse", "HEAD")
    (worktree / "topic.txt").write_text("topic work\nmore\n")
    _git(worktree, "commit", "-am", "topic second")
    _git(worktree, "push")
    _git(worktree, "reset", "--hard", first)
    _git(worktree, "update-ref", "refs/remotes/origin/topic", first)
    _make_old(worktree)
    assert _git(worktree, "rev-parse", "HEAD") == first
    assert _git(worktree, "rev-parse", "@{upstream}") == first
    assert MODULE._pushed_and_stale(worktree) is False


def test_pushed_and_stale_rejects_deleted_remote_branch(tmp_path) -> None:
    home, repo, bare = _fixture(tmp_path)
    worktree = _branch_worktree(repo, "topic")
    _make_old(worktree)
    assert MODULE._pushed_and_stale(worktree) is True
    cached = _git(worktree, "rev-parse", "@{upstream}")
    _git(bare, "update-ref", "-d", "refs/heads/topic")
    assert _git(worktree, "rev-parse", "@{upstream}") == cached
    assert MODULE._pushed_and_stale(worktree) is False


def test_deleted_remote_branch_is_rejected_even_when_head_is_main_ancestor(
    tmp_path, monkeypatch,
) -> None:
    home, repo, bare = _fixture(tmp_path)
    monkeypatch.setenv(MODULE.WORKTREE_MODE_ENV, "enabled")
    worktree = _branch_worktree(repo, "merged")
    _git(repo, "merge", "--ff-only", "merged")
    _git(repo, "push", "origin", "main")
    head = _git(worktree, "rev-parse", "HEAD")
    remote_head = _git(repo, "rev-parse", "refs/remotes/origin/main")
    assert _is_ancestor(repo, head, remote_head)
    before = _governor(home)
    assert before._worktree_identity(worktree) is not None
    assert _zombie_paths(before) == [worktree]
    cached = _git(worktree, "rev-parse", "@{upstream}")
    _git(bare, "update-ref", "-d", "refs/heads/merged")
    assert _git(worktree, "rev-parse", "@{upstream}") == cached
    after = _governor(home)
    assert after._worktree_identity(worktree) is None
    assert _zombie_paths(after) == []


def test_moved_remote_branch_is_rejected_when_head_is_main_ancestor(
    tmp_path, monkeypatch,
) -> None:
    home, repo, bare = _fixture(tmp_path)
    monkeypatch.setenv(MODULE.WORKTREE_MODE_ENV, "enabled")
    worktree = _branch_worktree(repo, "merged")
    _git(repo, "merge", "--ff-only", "merged")
    _git(repo, "push", "origin", "main")
    _git(bare, "update-ref", "refs/heads/merged", _git(repo, "rev-parse", "main~1"))
    assert _governor(home)._worktree_identity(worktree) is None
    assert _zombie_paths(_governor(home)) == []


def test_deleted_remote_branch_is_rejected_even_when_content_is_in_main(
    tmp_path, monkeypatch,
) -> None:
    home, repo, bare = _fixture(tmp_path)
    monkeypatch.setenv(MODULE.WORKTREE_MODE_ENV, "enabled")
    worktree = _branch_worktree(repo, "squashed")
    _git(repo, "merge", "--squash", "squashed")
    _git(repo, "commit", "-m", "squash squashed")
    _git(repo, "push", "origin", "main")
    head = _git(worktree, "rev-parse", "HEAD")
    remote_head = _git(repo, "rev-parse", "refs/remotes/origin/main")
    assert not _is_ancestor(repo, head, remote_head)
    assert MODULE._content_in_main(repo, head, remote_head) is True
    assert _governor(home)._worktree_identity(worktree) is not None
    _git(bare, "update-ref", "-d", "refs/heads/squashed")
    after = _governor(home)
    assert after._worktree_identity(worktree) is None
    assert _zombie_paths(after) == []


@pytest.mark.parametrize("merged", [False, True])
def test_custom_fetch_alias_does_not_prove_actual_upstream(tmp_path, merged) -> None:
    home, repo, bare = _fixture(tmp_path)
    worktree = _branch_worktree(repo, "topic")
    if merged:
        _git(repo, "merge", "--ff-only", "topic")
        _git(repo, "push", "origin", "main")
    head = _git(worktree, "rev-parse", "HEAD")
    # A custom fetch mapping makes the cached name look like origin/topic even though
    # the configured upstream is the absent remote branch "actual".
    _git(repo, "config", "--replace-all", "remote.origin.fetch",
         "+refs/heads/main:refs/remotes/origin/main")
    _git(repo, "config", "--add", "remote.origin.fetch",
         "+refs/heads/actual:refs/remotes/origin/topic")
    _git(worktree, "config", "branch.topic.merge", "refs/heads/actual")
    assert _git(worktree, "rev-parse", "--symbolic-full-name", "@{upstream}") == "refs/remotes/origin/topic"
    assert _git(worktree, "rev-parse", "@{upstream}") == head
    assert _git(worktree, "for-each-ref", "--format=%(upstream:remotename) %(upstream:remoteref)",
                "refs/heads/topic") == "origin refs/heads/actual"
    assert not _git(bare, "for-each-ref", "--format=%(refname)", "refs/heads/actual")
    _make_old(worktree)
    assert MODULE._exact_upstream_head(worktree) is None
    assert not MODULE._pushed_and_stale(worktree)
    assert _governor(home)._worktree_identity(worktree) is None


def test_detached_main_ancestor_is_preserved_even_when_enabled(tmp_path, monkeypatch) -> None:
    home, repo, _bare = _fixture(tmp_path)
    monkeypatch.setenv(MODULE.WORKTREE_MODE_ENV, "enabled")
    detached = repo / ".worktrees" / "detached-main"
    _git(repo, "worktree", "add", "--detach", str(detached), "main")
    assert _governor(home)._worktree_identity(detached) is None
    assert _zombie_paths(_governor(home)) == []
    assert detached.exists()


def test_missing_upstream_on_main_ancestor_is_preserved(tmp_path) -> None:
    home, repo, _bare = _fixture(tmp_path)
    worktree = _branch_worktree(repo, "merged")
    _git(repo, "merge", "--ff-only", "merged")
    _git(repo, "push", "origin", "main")
    _git(worktree, "branch", "--unset-upstream")
    assert _governor(home)._worktree_identity(worktree) is None
    assert worktree.exists()


@pytest.mark.parametrize("change", ["delete", "rewrite"])
def test_target_is_rechecked_after_initial_main_ref_cache(tmp_path, change) -> None:
    home, repo, bare = _fixture(tmp_path)
    worktree = _branch_worktree(repo, "merged")
    _git(repo, "merge", "--ff-only", "merged")
    _git(repo, "push", "origin", "main")
    governor = _governor(home)
    assert governor._worktree_identity(worktree) is not None
    # Same governor, same pass-wide main cache; the target branch must nonetheless
    # be checked again before returning the proof or removing anything.
    if change == "delete":
        _git(bare, "update-ref", "-d", "refs/heads/merged")
    else:
        _git(bare, "update-ref", "refs/heads/merged", _git(repo, "rev-parse", "main~1"))
    assert governor._worktree_identity(worktree) is None
    assert worktree.exists()
