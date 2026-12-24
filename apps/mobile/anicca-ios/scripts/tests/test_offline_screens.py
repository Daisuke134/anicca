"""The offline capture never reaches the live chat, and keeps what it took before a failure."""
import json
import re
import runpy
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from uuid import uuid4

APP = Path(__file__).resolve().parents[2]
SCRIPT = APP / "scripts/export-offline-screens.py"
NAMES = runpy.run_path(str(SCRIPT))["NAMES"]


class OfflineScreens(unittest.TestCase):
    def test_the_test_and_the_export_name_the_same_screens(self):
        swift = (APP / "aniccaiosUITests/OfflineScreensTests.swift").read_text()
        self.assertEqual(tuple(re.findall(r'shot\("([^"]+)"\)', swift)), NAMES)

    def test_nothing_reaches_a_server(self):
        swift = (APP / "aniccaiosUITests/OfflineScreensTests.swift").read_text()
        self.assertIn('launchEnvironment["V13_MANAGER_BASE_URL"] = "offline-screens"', swift)
        self.assertNotIn("-uiTesting", swift)  # would share one backend identity
        script = (APP / "scripts/capture-offline-screens.sh").read_text()
        self.assertIn("INFOPLIST_KEY_ANICCA_PROXY_BASE_URL=http://127.0.0.1:9", script)
        self.assertIn("-configuration Release", script)

    def run_export(self, names, code, summary):
        with tempfile.TemporaryDirectory() as base:
            folder = Path(base) / "in"
            folder.mkdir()
            assets = []
            for name in names:
                file = folder / f"{uuid4()}.png"
                file.write_bytes(name.encode())
                assets.append({"suggestedHumanReadableName": f"{name}_0_{uuid4()}.png", "exportedFileName": file.name})
            (folder / "manifest.json").write_text(json.dumps([{"attachments": assets}]))
            report = Path(base) / "ja.json"
            report.write_text(json.dumps(summary))
            out = Path(base) / "ja"
            run = subprocess.run([sys.executable, SCRIPT, folder, out, report, code], capture_output=True, text=True)
            return run, sorted(p.stem for p in out.iterdir())

    def test_a_full_pass(self):
        run, kept = self.run_export(NAMES, "0", {"passedTests": 1, "failedTests": 0})
        self.assertEqual((run.returncode, kept), (0, sorted(NAMES)), run.stdout)

    def test_a_failure_keeps_earlier_screens_and_names_the_reason(self):
        run, kept = self.run_export(NAMES[:3], "65", {"passedTests": 0, "failedTests": 1,
                                                       "testFailures": [{"failureText": "Daily words\ndid not open."}]})
        self.assertEqual((run.returncode, kept), (1, sorted(NAMES[:3])))
        self.assertIn("::error::Offline screens (ja): Daily words did not open.; missing: 20-daily-words", run.stdout)

    def test_a_missing_screen_fails_even_when_the_test_passed(self):
        run, _ = self.run_export(NAMES[1:], "0", {"passedTests": 1, "failedTests": 0})
        self.assertEqual(run.returncode, 1)


if __name__ == "__main__":
    unittest.main()
