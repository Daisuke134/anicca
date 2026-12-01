import subprocess
import sys
from pathlib import Path
import tempfile
import os


def test_publish_prepare_generates_agent_files(tmp_path):
    ROOT = Path(__file__).resolve().parents[1]
    SCRIPT = ROOT / "scripts" / "publish_prepare.sh"
    # create a minimal skill dir
    skill = tmp_path / "skill"
    skill.mkdir()
    # minimal SKILL.md with YAML frontmatter
    skill.write_text("""---
name: sample-skill
description: >
  Sample skill description.
---

# sample
""", encoding='utf-8')
    listing = tmp_path / "LISTING.md"
    listing.write_text("""Primary Model: Claude Sonnet 4.6 · category: テスト · tags: a

| cycle | price | cap | trial |
| week | $1.00 | 10 | No Free Trial |

## Title
Sample Listing
""", encoding='utf-8')
    icon = tmp_path / "icon.png"
    icon.write_bytes(b"PNG")

    # set isolated publisher HOME
    publish_home = tmp_path / "publisher_home"
    env = os.environ.copy()
    env["CAPAFY_PUBLISH_HOME"] = str(publish_home)
    env["LIFE_MANAGER_STATE_HOME"] = str(tmp_path)

    # run the script; it may exit nonzero later, we only care about side-effects
    try:
        subprocess.run([str(SCRIPT), str(skill), str(listing), str(icon)], env=env, cwd=str(ROOT), check=False, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=20)
    except subprocess.TimeoutExpired:
        pass

    ws_sk = publish_home / ".openclaw" / "workspace" / "skills" / "sample-skill"
    # The script creates a workspace copy under CAPAFY_PUBLISH_HOME/.openclaw/workspace
    assert ws_sk.exists(), f"workspace skill missing: {ws_sk}"
    assert (ws_sk / "AGENTS.md").exists(), "AGENTS.md not written"
    assert (ws_sk / "SOUL.md").exists(), "SOUL.md not written"
    assert (ws_sk / "IDENTITY.md").exists(), "IDENTITY.md not written"
    # no BOOTSTRAP.md
    assert not (ws_sk / "BOOTSTRAP.md").exists(), "BOOTSTRAP.md should be removed"
    # openclaw.json must include skipBootstrap true
    oc = publish_home / ".openclaw" / "openclaw.json"
    assert oc.exists(), "openclaw.json missing"
    txt = oc.read_text(encoding='utf-8')
    assert 'skipBootstrap' in txt
