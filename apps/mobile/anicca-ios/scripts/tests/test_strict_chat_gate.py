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
CHAT = "06-chat-reply"
CHOOSE_LOW = '- tapOn: { text: "^Feeling low$", retryTapIfNoChange: false }'
OPEN_MENU = '- tapOn: { id: "v13-chat-add", retryTapIfNoChange: false }'



class ChatGateTests(unittest.TestCase):
    def test_chat_is_a_distinct_required_flow(self):
        self.assertIn(f'"{CHAT}"', RUNNER.split("FLOWS=(")[1].split(")")[0])
        launched = re.findall(r'^run_flow "([^"]+)"', RUNNER, re.MULTILINE)
        self.assertEqual(launched[-2:], ["05-settings-round-trip", CHAT])
        self.assertEqual(launched.count(CHAT), 1)
        self.assertTrue((GATE / f"{CHAT}.yaml").is_file())

    def test_manifest_records_every_flow_including_failed_chat(self):
        names = re.findall(r'^run_flow "([^"]+)"', RUNNER, re.MULTILINE)
        writer = RUNNER.split("# --- 4. Verdict", 1)[1].split("<<'PY'\n", 1)[1].split("\nPY\n", 1)[0]
        with tempfile.TemporaryDirectory() as tmp:
            for status in ("passed", "failed"):
                results = ",".join(name + "=" + (status if name == CHAT else "passed") for name in names)
                args = [tmp, "start", "end", "1.0", "123", "commit", "cli", "runtime",
                        "device", results, '{"status":"passed"}']
                subprocess.run([sys.executable, "-", *args], input=writer, text=True,
                               env={}, capture_output=True, check=True)
                manifest = json.loads(Path(tmp, "gate-result.json").read_text())
                self.assertEqual([row["name"] for row in manifest["flows"]], names)
                self.assertEqual(manifest["flows"][-1], {"name": CHAT, "status": status})

    def test_gate_and_capture_check_freshness_before_sending(self):
        for flow, send, shot in [
            (CAPTURE / "capture.yaml", "- pressKey: Enter", "16b-chat-reply"),
            (CAPTURE / "phone.yaml", '- tapOn: { id: "v13-chat-send", retryTapIfNoChange: false }', "16-phone-reply"),
            (GATE / f"{CHAT}.yaml", CHOOSE_LOW, "gate-06-chat-reply"),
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

    def test_no_second_send_on_runner_timeout_or_driver_failure(self):
        # Exercise the shell function with a stub instead of starting Maestro.
        function = RUNNER[RUNNER.index("run_flow() {"):].split("\n}", 1)[0] + "\n}"
        ok = '<testsuite tests="1"><testcase name="chat"/></testsuite>'
        cases = [
            (0, ok, 0, True), (1, ok, 0, False), (124, ok, 0, False),
            (0, "", 0, False), (0, "<testsuite/>", 0, False),
            (0, "<testsuite", 0, False),
            (0, "<testsuite><testcase><skipped/></testcase></testsuite>", 0, False),
            (0, "<testsuite><testcase><failure/></testcase></testsuite>", 0, False),
            (0, ok, 1, False), (0, "stale", 0, False),
            (0, '<testsuite skipped="1"><testcase/></testsuite>', 0, False),
            (0, '<testsuite><testcase status="notrun"/></testsuite>', 0, False),
            (0, '<testsuite><testcase/><testcase/></testsuite>', 0, False),
            (0, '<testsuites>' + ok + '</testsuites>', 0, True),
        ]
        for rc, report, earlier_failure, passed in cases:
            with self.subTest(rc=rc, report=report, earlier_failure=earlier_failure), tempfile.TemporaryDirectory() as tmp:
                Path(tmp, "logs").mkdir()
                Path(tmp, "junit").mkdir()
                if report == "stale":
                    Path(tmp, "junit/06-chat-reply.xml").write_text(ok)
                script = """
set -uo pipefail
EVIDENCE=$1
UDID=dummy
OVERALL=$EARLIER
FLOW_STATUS=()
run_capped() {
  echo call >> "$EVIDENCE/calls"
  echo '[Passed] teardown IOSDriverTimeoutException'
  if [[ -n "$REPORT" ]]; then echo "$REPORT" > "$EVIDENCE/junit/06-chat-reply.xml"; fi
  return "$CODE"
}
reboot_sim() { exit 99; }
""" + function + """
run_flow "06-chat-reply"
echo "$OVERALL ${FLOW_STATUS[*]}"
"""
                result = subprocess.run(["bash", "-c", script, "_", tmp],
                                        env={"CODE": str(rc), "PATH": "/bin:/usr/bin",
                                             "REPORT": report, "EARLIER": str(earlier_failure)},
                                        capture_output=True, text=True, check=True)
                if earlier_failure or report == "stale":
                    self.assertFalse(Path(tmp, "calls").exists())
                else:
                    self.assertEqual(Path(tmp, "calls").read_text(), "call\n")
                expected = "0 06-chat-reply=passed" if passed else "1 06-chat-reply=failed"
                self.assertEqual(result.stdout.splitlines()[-1], expected)

    def test_simulator_account_prompt_49351270523_never_receives_chat(self):
        source = (GATE / f"{CHAT}.yaml").read_text()
        gate, rest = source.split('- extendedWaitUntil: { visible: { id: "v13-chat-input"')
        self.assertIn('when:', gate)
        title = re.search(r"visible: '([^']+)'", gate).group(1)
        for sep in (" ", "\u00a0"):
            self.assertRegex("Sign in to Apple" + sep + "Account", title)
        for other in ("Delete account", "Cancel", "Apple Account", "Sign in to another account"):
            self.assertNotRegex(other, title)
        self.assertIn('text: "Cancel"', gate)
        self.assertNotIn("optional: true", gate)
        # A relaunch opens the elder's room, so the gate must open chat itself, after the alert is gone.
        self.assertGreater(gate.index('- tapOn: { id: "elder-talk"'), gate.index('text: "Cancel"'))
        self.assertNotIn("inputText:", gate)
        self.assertNotIn('text: "OK"', source)
        self.assertNotIn("- inputText:", source)
        self.assertIn("- assertNotVisible: '" + title + "'", rest.split(OPEN_MENU)[0])

    def test_feeling_low_uses_a_fresh_menu_and_only_one_tap(self):
        source = (GATE / f"{CHAT}.yaml").read_text()
        self.assertIn("ANICCA_LANG: en", source)
        self.assertEqual(source.count(OPEN_MENU), 1)
        self.assertEqual(source.count(CHOOSE_LOW), 1)
        before, choice = source.split(OPEN_MENU)
        self.assertIn('- assertNotVisible: { text: "^Feeling low$" }', before)
        self.assertIn('- assertNotVisible: { id: "v13-chat-send" }', before)
        self.assertNotIn('pressKey:', source)
        self.assertNotIn('inputText:', source)
        self.assertNotIn('optional:', choice)
        self.assertNotIn('repeat:', choice)
        self.assertEqual(choice.count('tapOn:'), 1)
        opened, sent = choice.split(CHOOSE_LOW)
        self.assertIn('- assertVisible: { text: "^Doing it now$" }', opened)
        proof = sent.split("- takeScreenshot: gate-06-chat-reply")[0]
        self.assertIn('- assertNotVisible: { text: "^Doing it now$" }', proof)
        self.assertIn('- assertNotVisible: { text: "^Feeling low$", index: 1 }', proof)
        self.assertLess(proof.index('- assertNotVisible: { text: "^Doing it now$" }'),
                        proof.index('- assertVisible: { text: "^Feeling low$" }'))
        self.assertIn('- assertNotVisible: { id: "v13-chat-send" }', proof)
        self.assertIn('- assertNotVisible: { id: "v13-voice-call" }', proof)
        self.assertIn('- assertVisible: { id: "v13-gift" }', proof)
        self.assertIn('- assertVisible: { id: "v13-menu-button" }', proof)
