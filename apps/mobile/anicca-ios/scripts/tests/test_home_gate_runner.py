"""Exercise the gate's manifest writer using the checked-in shell source."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "run-e2e-gate.sh"


class GateRunnerTests(unittest.TestCase):
    def test_v13_reports_a_chat_menu_and_no_autonomous_quote_claim(self):
        source = SCRIPT.read_text()
        writer = source.split("# --- 4. Verdict", 1)[1].split("<<'PY'\n", 1)[1].split("\nPY\n", 1)[0]
        for status in ("passed", "failed"):
            verdict = json.dumps(dict(status=status, menu_reminders=status == "passed",
                                      menu_close=True, menu_habits=False,
                                      manual_goal_field=False, fifth_tab_present=False))
            with tempfile.TemporaryDirectory() as d:
                args = [d, "start", "end", "1.12.5", "123", "sha", "cli", "runtime",
                        "device", "03b-living-home-words-changed=passed", verdict]
                subprocess.run([sys.executable, "-", *args], input=writer, text=True,
                               env={}, capture_output=True, check=True)
                data = json.loads(Path(d, "gate-result.json").read_text())
                row, = data["extra_checks"]
                self.assertEqual(row["name"], "v13-chat-menu")
                self.assertEqual(row["status"], status)
                self.assertEqual(row["menu_reminders"], status == "passed")
                self.assertTrue(row["menu_close"])
                self.assertFalse(row["menu_habits"])
                self.assertFalse(row["manual_goal_field"])
                self.assertFalse(row["fifth_tab_present"])
                self.assertNotIn("t0_quote", row)
        self.assertIn("--menu", source.split("scripts/e2e_gate_quote_check.py", 1)[1].splitlines()[0])
