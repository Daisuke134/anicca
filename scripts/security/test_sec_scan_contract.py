import os
import subprocess
import tempfile
import textwrap
import unittest
from pathlib import Path

import pii_shape_scan


ROOT = Path(__file__).resolve().parents[2]
WORKFLOW = ROOT / ".github" / "workflows" / "sec-scan.yml"
YOUTUBE_CREATOR = (
    ROOT / "skills" / "youtube-channel-creator" / "scripts" / "create_channel.py"
)


class SecurityScanWorkflowContractTests(unittest.TestCase):
    def setUp(self):
        self.workflow = WORKFLOW.read_text(encoding="utf-8")

    def test_product_scope_compares_both_sides_of_the_actual_parent(self):
        step = self.workflow.split("id: scope", 1)[1].split("run: |\n", 1)[1]
        script = textwrap.dedent(step.split("\n\n", 1)[0])
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            output = repo / ".git" / "output"

            def git(*args):
                return subprocess.check_output(
                    ["git", "-c", "user.name=Test", "-c", "user.email=test@example.org",
                     "-c", "commit.gpgsign=false", *args], cwd=repo, text=True,
                ).strip()

            def check_scope(expected, base="HEAD^1", **extra):
                output.write_text("")
                env = dict(os.environ, BASE_SHA=git("rev-parse", base), GITHUB_OUTPUT=str(output), **extra)
                subprocess.run(["bash", "-e", "-c", script], cwd=repo, env=env, check=True)
                self.assertEqual(output.read_text().strip(), expected)

            def commit(message):
                git("add", "-A")
                git("commit", "-qm", message)

            git("init", "-q")
            loop = repo / "runtime/loop/control.py"
            loop.parent.mkdir(parents=True)
            loop.write_text("original")
            commit("base")

            docs = [
                repo / "docs/superpowers/specs/roadmap-status.json",
                repo / "docs/superpowers/specs/2026-12-10-anicca-7pillar-architecture-and-roadmap.md",
                repo / "apps/anicca-aside/README.md",
            ]
            for doc in docs:
                doc.parent.mkdir(parents=True, exist_ok=True)
                doc.write_text("original")
            commit("add documents")
            check_scope("")
            for doc in docs:
                doc.write_text("updated")
                commit("one document")
                check_scope("product_only=true")
            for doc in docs:
                doc.write_text("joint update")
            commit("documents together")
            check_scope("product_only=true")
            check_scope("", base="HEAD")
            git("commit", "--allow-empty", "-qm", "empty")
            check_scope("")
            docs[0].write_text("mixed")
            loop.write_text("also changed")
            commit("documents and runtime")
            check_scope("")
            docs[0].chmod(0o755)
            commit("mode change")
            check_scope("")
            docs[1].rename(docs[1].with_suffix(".md.bak"))
            commit("rename document")
            check_scope("")
            docs[1].with_suffix(".md.bak").write_text("similar name")
            commit("edit unlisted document")
            check_scope("")
            docs[0].unlink()
            docs[0].symlink_to("other")
            commit("replace with link")
            check_scope("")
            docs[2].unlink()
            commit("delete document")
            check_scope("")

            product = repo / "models/manager/product/elder_plan.py"
            plan = repo / "docs/superpowers/plans/elder-week.md"
            spec = repo / "docs/superpowers/specs/ios-elder-sit-length.md"
            for path in (product, plan, spec, repo / "docs/team/BOARD.md"):
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("product")
            commit("product")
            check_scope("product_only=true")
            check_scope("", base="HEAD")

            product.write_text("changed")
            loop.write_text("updated")
            commit("mixed")
            check_scope("")

            unknown = repo / "docs/superpowers/specs/ios-unknown.md"
            unknown.write_text("unknown")
            commit("unknown document")
            check_scope("")

            research = repo / "models/manager/eval/score.py"
            for path in (
                research,
                repo / "docs/research/manager/paper/report.md",
                repo / "evals/promptfoo/judge.py",
                repo / "products/anicca-products/apps/api/src/relay.js",
                repo / "docs/superpowers/specs/r12-psych201-development.md",
            ):
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("new")
            commit("manager research and product")
            check_scope("product_only=true")
            research.write_text("updated")
            commit("edit evaluation")
            check_scope("product_only=true")
            check_scope("", base="HEAD")
            check_scope("", GIT_CONFIG_COUNT="1", GIT_CONFIG_KEY_0="diff.orderFile",
                        GIT_CONFIG_VALUE_0=str(repo / "missing-order-file"))
            docs[1].write_text("restored")
            research.write_text("mixed")
            commit("progress and research")
            check_scope("")
            docs[1].write_text("progress")
            research.write_text("mixed again")
            commit("progress edits and research")
            check_scope("")
            research.chmod(0o755)
            commit("make executable")
            check_scope("")
            research.chmod(0o644)
            research.rename(research.with_name("other.py"))
            commit("rename within evaluation")
            check_scope("")
            research.with_name("other.py").unlink()
            commit("delete evaluation")
            check_scope("")
            research.write_text("added")
            loop.write_text("native change")
            commit("manager and loop")
            check_scope("")

            loop.rename(product.parent / "control.py")
            commit("rename into product")
            check_scope("")

    def test_gitleaks_scans_worktree_and_full_history_with_fingerprint_baseline(self):
        self.assertIn("gitleaks dir .", self.workflow)
        self.assertNotIn("gitleaks detect", self.workflow)
        self.assertIn("--log-opts=--all", self.workflow)
        self.assertTrue((ROOT / ".gitleaksignore").is_file())
        git_scan_lines = [
            line
            for line in self.workflow.splitlines()
            if "gitleaks git ." in line
        ]
        self.assertTrue(git_scan_lines)

    def test_pii_gate_uses_redacted_path_scoped_fingerprints(self):
        self.assertIn("scripts/security/pii_shape_scan.py", self.workflow)
        self.assertIn(".pii-shape-allowlist", self.workflow)
        self.assertNotIn("grep -rIE", self.workflow)

    def test_pii_allowlist_contains_no_stale_fingerprint(self):
        allowlist_path = ROOT / ".pii-shape-allowlist"
        allowed = pii_shape_scan.load_allowlist(allowlist_path)
        actual = {
            finding.fingerprint
            for finding in pii_shape_scan.scan_paths(
                pii_shape_scan.discover_paths([ROOT]),
                root=ROOT,
            )
        }
        self.assertEqual(allowed - actual, frozenset())

    def test_python_job_runs_an_explicit_security_manifest(self):
        self.assertIn(".github/python-security-tests.txt", self.workflow)
        self.assertNotIn("find . -name 'test_*.py'", self.workflow)

    def test_youtube_phone_comes_only_from_runtime_configuration(self):
        source = YOUTUBE_CREATOR.read_text(encoding="utf-8")
        self.assertIn('default=os.environ.get("DAIS_PHONE")', source)
        self.assertIn("PHONE_REQUIRED", source)


if __name__ == "__main__":
    unittest.main()
