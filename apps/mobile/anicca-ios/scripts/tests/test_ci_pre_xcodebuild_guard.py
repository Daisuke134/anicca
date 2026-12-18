#!/usr/bin/env python3
"""Tests for ci_scripts/ci_pre_xcodebuild.sh (Xcode Cloud closed-train guard).

Run: python3 scripts/tests/test_ci_pre_xcodebuild_guard.py
"""
import os
import shutil
import tempfile
import unittest
from pathlib import Path

APP_DIR = Path(__file__).resolve().parents[2]
SCRIPT = APP_DIR / "ci_scripts" / "ci_pre_xcodebuild.sh"

PBXPROJ_TEMPLATE = """\
/* Begin XCBuildConfiguration section */
\t\tABCD0001 /* Release */ = {{
\t\t\tisa = XCBuildConfiguration;
\t\t\tbuildSettings = {{
\t\t\t\tCURRENT_PROJECT_VERSION = 864;
\t\t\t\tMARKETING_VERSION = {version};
\t\t\t}};
\t\t}};
\t\tABCD0002 /* Release */ = {{
\t\t\tisa = XCBuildConfiguration;
\t\t\tbuildSettings = {{
\t\t\t\tCURRENT_PROJECT_VERSION = 864;
\t\t\t\tMARKETING_VERSION = {second};
\t\t\t}};
\t\t}};
/* End XCBuildConfiguration section */
"""

RELEASED = "# version  date  state\n1.11.3   2026-11-29  READY_FOR_SALE\n"


class GuardTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="xcc-guard-"))
        (self.tmp / "ci_scripts").mkdir()
        shutil.copy2(SCRIPT, self.tmp / "ci_scripts" / SCRIPT.name)
        os.chmod(self.tmp / "ci_scripts" / SCRIPT.name, 0o755)
        (self.tmp / "aniccaios.xcodeproj").mkdir()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def write_project(self, version, second=None):
        body = PBXPROJ_TEMPLATE.format(version=version, second=second or version)
        (self.tmp / "aniccaios.xcodeproj" / "project.pbxproj").write_text(body)

    def run_guard(self, **env):
        import subprocess

        run_env = {"PATH": os.environ["PATH"], **env}
        proc = subprocess.run(
            ["/bin/sh", str(self.tmp / "ci_scripts" / SCRIPT.name)],
            capture_output=True,
            text=True,
            env=run_env,
        )
        self.last_output = proc.stdout + proc.stderr
        return proc.returncode

    def test_released_version_fails_fast(self):
        self.write_project("1.11.3")
        (self.tmp / "RELEASED-VERSIONS.txt").write_text(RELEASED)
        self.assertEqual(self.run_guard(), 1)
        self.assertIn("ITMS-90186", self.last_output)
        self.assertIn("bump-ios-version.sh", self.last_output)

    def test_open_version_passes(self):
        self.write_project("1.11.5")
        (self.tmp / "RELEASED-VERSIONS.txt").write_text(RELEASED)
        self.assertEqual(self.run_guard(), 0)
        self.assertIn("1.11.5 is not a released version", self.last_output)

    def test_inconsistent_targets_fail(self):
        self.write_project("1.11.5", second="1.11.3")
        (self.tmp / "RELEASED-VERSIONS.txt").write_text(RELEASED)
        self.assertEqual(self.run_guard(), 1)
        self.assertIn("disagree on MARKETING_VERSION", self.last_output)

    def test_released_version_can_be_forced(self):
        self.write_project("1.11.3")
        (self.tmp / "RELEASED-VERSIONS.txt").write_text(RELEASED)
        self.assertEqual(self.run_guard(ALLOW_CLOSED_TRAIN="1"), 0)
        self.assertIn("ALLOW_CLOSED_TRAIN=1", self.last_output)

    def test_missing_released_list_skips_check(self):
        self.write_project("1.11.3")
        self.assertEqual(self.run_guard(), 0)
        self.assertIn("skipping closed-train check", self.last_output)


if __name__ == "__main__":
    unittest.main(verbosity=2)
