"""Exercise the release helper with an isolated Expo config and generated IPA fixtures."""
import json
import os
from pathlib import Path
import plistlib
import subprocess
import sys
import tempfile
import unittest
import zipfile

APP = Path(__file__).resolve().parents[1]
COMMAND = [sys.executable, str(APP / "scripts/release-version.py")]


class ReleaseVersion(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.config = self.root / "app.json"
        self.original = json.loads((APP / "app.json").read_text())
        self.config.write_text(json.dumps(self.original))
        self.info = dict(CFBundleIdentifier="com.dailydhamma.app",
                         CFBundleShortVersionString="1.2.3", CFBundleVersion="202612301245")

    def run_tool(self, *args, **env):
        values = dict(MARKETING_VERSION="1.2.3", BUILD_NUMBER="202612301245")
        return subprocess.run(COMMAND + list(args), cwd=self.root, capture_output=True,
                              env={**os.environ, **values, **env}, text=True)

    def test_prepare_only_changes_release_fields(self):
        result = self.run_tool("prepare")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.original["expo"]["version"] = "1.2.3"
        self.original["expo"]["ios"]["buildNumber"] = "202612301245"
        self.assertEqual(json.loads(self.config.read_text()), self.original)

    def test_invalid_input_keeps_config(self):
        for change in (dict(MARKETING_VERSION=""), dict(BUILD_NUMBER="42"),
                       dict(BUILD_NUMBER="43\nOTHER=1"), dict(MARKETING_VERSION="1.2.test")):
            with self.subTest(change=change):
                self.assertNotEqual(self.run_tool("prepare", **change).returncode, 0)
                self.assertEqual(json.loads(self.config.read_text()), self.original)

    def test_export_requires_one_matching_app(self):
        for change in ({}, dict(CFBundleVersion="42"), dict(CFBundleShortVersionString="1.2.2"),
                       dict(CFBundleIdentifier="wrong.app"), "missing", "multiple", "missing_second_plist"):
            with self.subTest(change=change):
                with zipfile.ZipFile(self.root / "app.ipa", "w") as ipa:
                    ipa.writestr("Payload/App.app/Frameworks/Other.framework/Info.plist", b"ignored")
                    if change != "missing":
                        attrs = {**self.info, **(change if isinstance(change, dict) else {})}
                        ipa.writestr("Payload/App.app/Info.plist", plistlib.dumps(attrs, fmt=plistlib.FMT_BINARY))
                    if change == "missing_second_plist":
                        ipa.writestr("Payload/Other.app/Other", b"orphan")
                    if change == "multiple":
                        ipa.writestr("Payload/Other.app/Info.plist", plistlib.dumps(self.info))
                result = self.run_tool("verify", "app.ipa")
                self.assertEqual(result.returncode == 0, change == {}, result.stderr)


if __name__ == "__main__":
    unittest.main()
