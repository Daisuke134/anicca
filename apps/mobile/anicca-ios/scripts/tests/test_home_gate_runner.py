"""Exercise the gate's manifest writer using the checked-in shell source."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import yaml

SCRIPT = Path(__file__).resolve().parents[1] / "run-e2e-gate.sh"


class GateRunnerTests(unittest.TestCase):
    def test_elder_plans_require_products_and_enabled_purchase_without_buying(self):
        path = SCRIPT.parents[1] / "maestro/gate/05-settings-round-trip.yaml"
        _, commands = yaml.safe_load_all(path.read_text())
        price = commands[:commands.index({"takeScreenshot": "gate-05-plans-3-price"})]
        self.assertIn({"id": "paywall-plan-annual"},
                      [c["extendedWaitUntil"].get("visible") for c in price if "extendedWaitUntil" in c])
        self.assertIn({"assertVisible": {"id": "paywall-plan-monthly"}}, price)
        self.assertIn({"id": "paywall-billing-disclosure"},
                      [c["scrollUntilVisible"]["element"] for c in price if "scrollUntilVisible" in c])
        self.assertIn({"assertVisible": {"id": "paywall-plan-cta", "enabled": True}}, price)
        taps = [c["tapOn"]["id"] for c in commands if "tapOn" in c]
        self.assertNotIn("paywall-plan-cta", taps)
        self.assertIn("paywall-stay-free", taps)

    def test_every_numbered_gate_is_run(self):
        listed = SCRIPT.read_text().split("FLOWS=(", 1)[1].split(")", 1)[0].replace('"', "").split()
        files = [path.stem for path in (SCRIPT.parents[1] / "maestro/gate").glob("[0-9]*.yaml")]
        self.assertEqual(listed, sorted(files))

    def test_v13_reports_a_chat_menu_and_no_autonomous_quote_claim(self):
        source = SCRIPT.read_text()
        writer = source.split("# --- 4. Verdict", 1)[1].split("<<'PY'\n", 1)[1].split("\nPY\n", 1)[0]
        for status in ("passed", "failed"):
            verdict = json.dumps(dict(status=status, menu_reminders=status == "passed",
                                      menu_close=True, menu_habits=False,
                                      manual_goal_field=False, unexpected_tab=False))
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
                self.assertFalse(row["unexpected_tab"])
                self.assertNotIn("t0_quote", row)
        self.assertIn("--menu", source.split("scripts/e2e_gate_quote_check.py", 1)[1].splitlines()[0])
