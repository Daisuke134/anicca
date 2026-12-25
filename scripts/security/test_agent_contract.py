from __future__ import annotations

import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "verify-agent-contract.sh"
WORKFLOW = ROOT / ".github" / "workflows" / "sec-scan.yml"
CONTROL_ROOM = Path("control-room") / "CLAUDE.md"
HYPERFRAMES = Path("skills/video/hyperframes/capafy-o13-review")


class AgentContractTests(unittest.TestCase):
    def run_gate(self, root: Path) -> subprocess.CompletedProcess[str]:
        environment = {key: value for key, value in os.environ.items() if key != "LIFE_MANAGER_REPO" and not key.startswith("GITHUB_")}
        return subprocess.run(
            ["bash", str(SCRIPT), str(root)],
            capture_output=True,
            text=True,
            env=environment,
            check=False,
        )

    def fixture(self) -> Path:
        root = Path(tempfile.mkdtemp(prefix="agent-contract-"))
        (root / "AGENTS.md").write_text(
            """# Life Manager project instructions

canonical remote https://github.com/Daisuke134/life-manager.git
Read superpowers:using-superpowers first.
Use Astra Advisor orchestration when available.
Use Ponytail for the smallest implementation.
Remove that exact worktree without force.
Before branching run python3 -m models.manager.simulation.fleet_overlap --check <path>.
UI changes use Astryx; run python3 design/astryx/gate.py.
""",
            encoding="utf-8",
        )
        overlap = root / "models" / "manager" / "simulation" / "fleet_overlap.py"
        overlap.parent.mkdir(parents=True)
        overlap.write_text("# R-15 overlap preflight\n", encoding="utf-8")
        gate = root / "design" / "astryx" / "gate.py"
        gate.parent.mkdir(parents=True)
        gate.write_text("# Astryx check\n", encoding="utf-8")
        (root / "CLAUDE.md").write_text("@AGENTS.md\n", encoding="utf-8")
        control_room = root / CONTROL_ROOM
        control_room.parent.mkdir(parents=True)
        control_room.write_text(
            "# control-room context\n\ninherited from repository root ../AGENTS.md\n",
            encoding="utf-8",
        )
        hyperframes = root / HYPERFRAMES
        hyperframes.mkdir(parents=True)
        (hyperframes / "AGENTS.md").write_text("local rules\n", encoding="utf-8")
        (hyperframes / "CLAUDE.md").write_text("@AGENTS.md\n", encoding="utf-8")
        return root

    def test_canonical_agent_contract_passes(self):
        root = self.fixture()
        try:
            result = self.run_gate(root)
            self.assertEqual(result.returncode, 0, result.stderr)
        finally:
            shutil.rmtree(root)

    def test_missing_overlap_preflight_rule_fails(self):
        root = self.fixture()
        try:
            agents = root / "AGENTS.md"
            agents.write_text(
                "".join(line for line in agents.read_text(encoding="utf-8").splitlines(True)
                        if "fleet_overlap" not in line),
                encoding="utf-8",
            )
            result = self.run_gate(root)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("R-15 overlap preflight rule missing", result.stderr)
        finally:
            shutil.rmtree(root)

    def test_missing_overlap_preflight_module_fails(self):
        root = self.fixture()
        try:
            (root / "models" / "manager" / "simulation" / "fleet_overlap.py").unlink()
            result = self.run_gate(root)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("R-15 overlap preflight module missing", result.stderr)
        finally:
            shutil.rmtree(root)

    def test_missing_astryx_rule_fails(self):
        root = self.fixture()
        try:
            agents = root / "AGENTS.md"
            agents.write_text(agents.read_text(encoding="utf-8").replace("design/astryx/gate.py", ""), encoding="utf-8")
            result = self.run_gate(root)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Astryx design rule missing", result.stderr)
        finally:
            shutil.rmtree(root)

    def test_ui_change_without_astryx_fails(self):
        root = self.fixture()
        try:
            shutil.copy(ROOT / "design/astryx/gate.py", root / "design/astryx/gate.py")
            shutil.copy(ROOT / "design/astryx/gate.json", root / "design/astryx/gate.json")

            def git(*args):
                subprocess.run(["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@example.invalid",
                                "-c", "commit.gpgsign=false", *args], check=True, capture_output=True)

            git("init", "-q", "-b", "main")
            git("add", "-A")
            git("commit", "-qm", "start")
            result = self.run_gate(root)
            self.assertEqual(result.returncode, 0, result.stderr)
            (root / "page.html").write_text("<body style='color:#123456'>Hello</body>\n", encoding="utf-8")
            result = self.run_gate(root)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("a UI change does not use Astryx", result.stderr)
        finally:
            shutil.rmtree(root)

    def test_security_workflow_runs_the_gate(self):
        workflow = WORKFLOW.read_text(encoding="utf-8")
        self.assertIn("agent-contract:", workflow)
        self.assertIn("scripts/verify-agent-contract.sh", workflow)

    def test_stale_checkout_reference_fails(self):
        root = self.fixture()
        try:
            (root / "AGENTS.md").write_text(
                (root / "AGENTS.md").read_text(encoding="utf-8") + "Use " + "/" + "Users/anicca/anicca-project.\n",
                encoding="utf-8",
            )
            result = self.run_gate(root)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("stale checkout", result.stderr)
        finally:
            shutil.rmtree(root)

    def test_stale_nested_control_room_reference_fails(self):
        root = self.fixture()
        try:
            (root / CONTROL_ROOM).write_text(
                "inherited from " + "~/" + "anicca-project/CLAUDE.md\n", encoding="utf-8",
            )
            result = self.run_gate(root)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("nested", result.stderr)
        finally:
            shutil.rmtree(root)

    def test_nested_hyperframes_claude_must_import_local_agents(self):
        root = self.fixture()
        try:
            nested = root / HYPERFRAMES
            (nested / "CLAUDE.md").write_text("duplicate local rules\n", encoding="utf-8")
            result = self.run_gate(root)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("nested", result.stderr)
        finally:
            shutil.rmtree(root)

    def test_missing_nested_control_room_contract_fails(self):
        root = self.fixture()
        try:
            (root / CONTROL_ROOM).unlink()
            result = self.run_gate(root)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("control-room", result.stderr)
        finally:
            shutil.rmtree(root)

    def test_missing_nested_hyperframes_agents_fails(self):
        root = self.fixture()
        try:
            (root / HYPERFRAMES / "AGENTS.md").unlink()
            result = self.run_gate(root)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("HyperFrames AGENTS.md", result.stderr)
        finally:
            shutil.rmtree(root)

    def test_missing_nested_hyperframes_claude_fails(self):
        root = self.fixture()
        try:
            (root / HYPERFRAMES / "CLAUDE.md").unlink()
            result = self.run_gate(root)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("HyperFrames CLAUDE.md", result.stderr)
        finally:
            shutil.rmtree(root)

    def test_nested_hyperframes_claude_rejects_extra_content(self):
        root = self.fixture()
        try:
            (root / HYPERFRAMES / "CLAUDE.md").write_text(
                "@AGENTS.md\nextra instruction\n", encoding="utf-8",
            )
            result = self.run_gate(root)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("nested HyperFrames CLAUDE.md", result.stderr)
        finally:
            shutil.rmtree(root)

    def test_missing_claude_import_fails(self):
        root = self.fixture()
        try:
            (root / "CLAUDE.md").unlink()
            result = self.run_gate(root)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("CLAUDE.md", result.stderr)
        finally:
            shutil.rmtree(root)


if __name__ == "__main__":
    unittest.main()
