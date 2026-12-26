"""Offline release checks. Never launch the app, a simulator or a network call."""
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

APP = Path(__file__).resolve().parents[2]
GATE = APP / "maestro/gate"
CAPTURE = APP / "maestro/v13-live-capture"
RUNNER = (APP / "scripts/run-e2e-gate.sh").read_text()
LAST = "07-only-the-elders-room"



class ChatGateTests(unittest.TestCase):
    def test_no_gate_opens_a_chat(self):
        self.assertNotIn("06-chat-reply", RUNNER)
        for flow in GATE.glob("*.yaml"):
            with self.subTest(flow=flow.name):
                opened = [line for line in flow.read_text().splitlines() if "assertNotVisible" not in line]
                self.assertNotRegex("\n".join(opened), r'"(elder-talk|v13-menu-talk|v13-chat-[a-z-]+|v13-tab-3)"')

    def test_manifest_records_every_flow_including_a_failed_one(self):
        names = re.findall(r'^run_flow "([^"]+)"', RUNNER, re.MULTILINE)
        self.assertEqual(names, sorted(flow.stem for flow in GATE.glob("[0-9]*.yaml")))
        writer = RUNNER.split("# --- 4. Verdict", 1)[1].split("<<'PY'\n", 1)[1].split("\nPY\n", 1)[0]
        with tempfile.TemporaryDirectory() as tmp:
            for status in ("passed", "failed"):
                results = ",".join(name + "=" + (status if name == LAST else "passed") for name in names)
                args = [tmp, "start", "end", "1.0", "123", "commit", "cli", "runtime",
                        "device", results, '{"status":"passed"}']
                subprocess.run([sys.executable, "-", *args], input=writer, text=True,
                               env={}, capture_output=True, check=True)
                manifest = json.loads(Path(tmp, "gate-result.json").read_text())
                self.assertEqual([row["name"] for row in manifest["flows"]], names)
                self.assertEqual(manifest["flows"][-1], {"name": LAST, "status": status})

    def test_capture_checks_freshness_before_sending(self):
        for flow, send, shot in [
            (CAPTURE / "capture.yaml", "- pressKey: Enter", "16b-chat-reply"),
            (CAPTURE / "phone.yaml", '- tapOn: { id: "v13-chat-send", retryTapIfNoChange: false }', "16-phone-reply"),
        ]:
            with self.subTest(flow=flow.name):
                self.assertTrue(flow.is_file())
                # The capture workflow removes every assertVisible line outside Japanese.
                source = "\n".join(line for line in flow.read_text().splitlines()
                                   if "assertVisible" not in line)
                self.assertEqual(source.count(send), 1)
                before, after = source.split(send)
                before = before.rsplit("- inputText:", 1)[0]
                for state in ("reply", "typing", "retry", "offline"):
                    self.assertIn('- assertNotVisible: { id: "v13-chat-' + state + '" }', before)
                hook = after.split(shot)[0]
                self.assertIn(shot, after)
                # A standalone copy must not depend on its path relative to gate/.
                self.assertNotIn("runFlow:", hook)
                self.assertNotIn("optional:", hook)
                self.assertIn(r"""visible: { id: "v13-chat-reply", text: '(?s).*\S.*' }""", hook)
                self.assertIn("timeout: 25000", hook)
                for state in ("typing", "retry", "offline"):
                    self.assertIn('- assertNotVisible: { id: "v13-chat-' + state + '" }', hook)
                self.assertIn('- assertNotVisible: { id: "v13-chat-reply", index: 1 }', hook)


if __name__ == "__main__":
    unittest.main()
