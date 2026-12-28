import os
import plistlib
import subprocess
import sys
import time
from pathlib import Path
import pytest
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import disk_cleanup as dc

def git(cwd, *args):
    return subprocess.run(["git","-C",str(cwd),*args],check=True,capture_output=True,text=True).stdout.strip()

def test_native_emergency_plist_disables_worktrees():
    p=Path(__file__).parents[1]/"launchd"/"com.anicca.disk-watchdog.plist"
    if not p.exists(): p=Path(__file__).with_name("com.anicca.disk-watchdog.plist")
    assert plistlib.loads(p.read_bytes())["EnvironmentVariables"]["LIFE_MANAGER_DISK_WORKTREE_MODE"]=="disabled"

@pytest.mark.parametrize("mode", ["disabled","unknown",None])
@pytest.mark.parametrize("owner", ["zombie-worktree","worktree-dependencies"])
def test_emergency_mode_skips_discovery_and_sweep(tmp_path, monkeypatch, mode, owner):
    if mode is None:
        monkeypatch.delenv("LIFE_MANAGER_DISK_WORKTREE_MODE",raising=False)
    else:
        monkeypatch.setenv("LIFE_MANAGER_DISK_WORKTREE_MODE",mode)
    monkeypatch.setattr(dc,"_default_bootstrap_health",lambda *_:{"status":"not-applicable"})
    g=dc.HostDiskGovernor(home=tmp_path,state_dir=tmp_path/"state",usage=lambda:(0,1),lsof=lambda _:"confirmed-closed")
    monkeypatch.setattr(g,"_worktree_candidates",lambda **_:pytest.fail("worktree discovery forbidden"))
    assert g.discover_candidates(deadline=0)==[]
    target=tmp_path/"test-worktree"; target.mkdir()
    r=g.sweep([{"path":target,"class":"regenerable_output","owner":owner,"discovery":"allowlisted"}])
    assert target.exists() and r["preserved_reasons"]["worktree_cleanup_disabled"]==1

def test_cached_only_upstream_must_preserve(tmp_path):
    bare=tmp_path/"remote"; repo=tmp_path/"repo"; bare.mkdir(); repo.mkdir()
    git(bare,"init","--bare","--initial-branch=main"); git(repo,"init","--initial-branch=main")
    git(repo,"config","user.name","Synthetic"); git(repo,"config","user.email","synthetic@example.invalid")
    (repo/"test.txt").write_text("synthetic"); git(repo,"add","test.txt"); git(repo,"commit","-m","base")
    git(repo,"remote","add","origin",str(bare)); git(repo,"push","-u","origin","main")
    git(repo,"switch","-c","test-branch"); git(repo,"push","-u","origin","test-branch")
    age=time.time()-dc.PUSHED_WORKTREE_MIN_AGE_SECONDS-600; os.utime(repo,(age,age))
    assert dc._pushed_and_stale(repo) is True
    cached=git(repo,"rev-parse","@{upstream}")
    git(bare,"update-ref","-d","refs/heads/test-branch")
    assert git(repo,"rev-parse","@{upstream}")==cached
    assert dc._pushed_and_stale(repo) is False
