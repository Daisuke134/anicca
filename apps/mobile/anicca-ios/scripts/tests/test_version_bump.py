"""The app cannot change without a new version name."""
from pathlib import Path
import subprocess
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "check_version_bump.sh"
APP = "apps/mobile/anicca-ios"


class VersionBumpTests(unittest.TestCase):
    def check(self, old, new, changed):
        with tempfile.TemporaryDirectory() as root:
            git = lambda *a: subprocess.run(
                ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false",
                 "-c", "core.hooksPath=/dev/null", *a], cwd=root, check=True, capture_output=True)
            git("init", "-q")
            for version, text in ((old, "a"), (new, "b")):
                for name, body in ((f"{APP}/ci_scripts/release-profile.sh", f': "${{ANICCA_RELEASE_VERSION:={version}}}"\n'),
                                   (f"{APP}/{changed}", text)):
                    path = Path(root, name)
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_text(body)
                git("add", "-A")
                git("commit", "-qm", text)
            return subprocess.run(["/bin/sh", str(SCRIPT)], cwd=root, capture_output=True, text=True).returncode

    def test_app_changes_need_a_higher_version(self):
        app = "aniccaios/V13/A.swift"
        self.assertEqual(self.check("1.15.9", "1.15.10", app), 0)
        self.assertEqual(self.check("1.15.1", "1.15.1", app), 1)
        self.assertEqual(self.check("1.15.10", "1.15.9", app), 1)

    def test_tests_and_scripts_do_not(self):
        for path in ("aniccaiosUITests/A.swift", "scripts/a.py", "README.md"):
            self.assertEqual(self.check("1.15.1", "1.15.1", path), 0, path)


if __name__ == "__main__":
    unittest.main()
