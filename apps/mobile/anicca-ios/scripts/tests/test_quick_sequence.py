"""No live connection. Verify the sequence contract and reject stale receipts."""
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest

import yaml
from PIL import Image


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts/run-quick-sequence.py"
FLOW = ROOT / "maestro/manual/quick-sequence.yaml"


class QuickSequence(unittest.TestCase):
    def test_explicit_opt_in_is_required_before_using_a_device(self):
        run = subprocess.run([sys.executable, str(SCRIPT), "--lang", "en",
                              "--out", "/tmp/unused", "--udid", "booted"],
                             capture_output=True, text=True)
        self.assertNotEqual(run.returncode, 0)
        self.assertIn("--send-live", run.stderr)

    def test_only_the_named_booted_iphone_is_eligible(self):
        eligible = runpy.run_path(str(SCRIPT))["eligible"]
        device = {"deviceTypeIdentifier": "com.apple.CoreSimulator.SimDeviceType.iPhone-16",
                  "state": "Booted", "udid": "simulator-1"}
        self.assertTrue(eligible({".iOS-18": [device]}, "simulator-1"))
        self.assertFalse(eligible({".iOS-18": [device]}, "booted"))
        self.assertFalse(eligible({".watchOS-12": [device]}, "simulator-1"))
        for bad in ({"state": "Shutdown"}, {"deviceTypeIdentifier": "iPad"}):
            self.assertFalse(eligible({".iOS-18": [{**device, **bad}]}, "simulator-1"))

    def test_same_label_twice_targets_menu_and_never_retries(self):
        _, commands = yaml.safe_load_all(FLOW.read_text())
        self.assertEqual(commands.pop(0), {"assertTrue": "${CONFIRM_THREE_TURNS === 'yes'}"})
        taps = [step["tapOn"] for step in commands if "tapOn" in step]
        self.assertEqual(taps, [target for name in ("LATER", "LOW", "LOW")
                         for target in ({"id": "v13-chat-add", "retryTapIfNoChange": False},
                                        {"id": "v13-quick-reply", "text": "^${" + name + "}$",
                                         "retryTapIfNoChange": False})])
        for step in commands:
            self.assertIn(next(iter(step)), {"tapOn", "assertVisible", "assertNotVisible",
                                              "extendedWaitUntil", "takeScreenshot"})

    def test_stale_replies_fail_even_if_typing_disappears(self):
        _, commands = yaml.safe_load_all(FLOW.read_text())
        self.assertIn({"assertVisible": {"id": "v13-chat-first-message"}}, commands)
        first = 0
        for n in range(3):
            shot = commands.index({"takeScreenshot": "turn-" + str(n + 1)})
            turn = commands[first:shot]
            tap = next(i for i, v in enumerate(turn) if v.get("tapOn", {}).get("id") == "v13-quick-reply")
            self.assertIn({"assertNotVisible": {"id": "v13-chat-reply", "index": n}}, turn[:tap])
            post = turn[tap + 1:]
            self.assertIn({"extendedWaitUntil": {"visible": {
                "id": "v13-chat-reply", "text": r"(?s).*\S.*", "index": n},
                "timeout": 25000}}, post)
            self.assertIn({"assertNotVisible": {"id": "v13-chat-reply", "index": n + 1}}, post)
            for bad in ("typing", "retry", "offline", "send"):
                self.assertIn({"assertNotVisible": {"id": "v13-chat-" + bad}}, post)
            self.assertIn({"assertVisible": {"id": "v13-chat-dictate"}}, post)
            self.assertIn({"assertNotVisible": {"id": "v13-quick-reply"}}, post)
            label = "^${LOW}$" if n else "^${LATER}$"
            self.assertIn({"assertVisible": {"text": label, "index": max(0, n - 1)}}, post)
            self.assertIn({"assertNotVisible": {"text": label, "index": max(1, n)}}, post)
            first = shot + 1
        self.assertEqual(first, len(commands))

    def test_keys_are_actual_japanese_and_english_labels(self):
        labels = runpy.run_path(str(SCRIPT))["LABELS"]
        self.assertEqual(labels, {"ja": ("あとでやる", "ちょっとつらい"),
                                  "en": ("Later", "Feeling low")})
        source = (ROOT / "aniccaios/V13/ChatView.swift").read_text()
        for ja, en in zip(labels["ja"], labels["en"]):
            self.assertIn(f'L10n.t("{ja}", "{en}")', source)

    def receipts(self, root):
        (root / "junit.xml").write_text('<testsuites tests="1"><testsuite tests="1">'
                                       '<testcase/></testsuite></testsuites>')
        for n in range(1, 4):
            Image.new("RGB", (320, 640), (n, 0, 0)).save(root / f"turn-{n}.png")

    def test_rejects_missing_truncated_mismatched_and_duplicate_images(self):
        verify = runpy.run_path(str(SCRIPT))["verify"]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.receipts(root)
            self.assertEqual(len(verify(root)), 3)
            shot = root / "turn-3.png"
            good = shot.read_bytes()
            shot.unlink()
            with self.assertRaises(ValueError):
                verify(root)
            for bad in (b"not PNG", good[:9], good[:len(good)//2]):
                shot.write_bytes(bad)
                with self.subTest(size=len(bad)), self.assertRaises(ValueError):
                    verify(root)
            # Same pixels with a different compression level still count as duplicate.
            Image.new("RGB", (320, 640), (1, 0, 0)).save(shot, compress_level=0)
            with self.assertRaises(ValueError):
                verify(root)
            Image.new("RGB", (640, 320), (3, 0, 0)).save(shot)
            with self.assertRaises(ValueError):
                verify(root)

    def test_rejects_skipped_or_inconsistent_counts_at_any_level(self):
        verify = runpy.run_path(str(SCRIPT))["verify"]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.receipts(root)
            for xml in ("<testsuite/>", '<testsuite skipped="1"><testcase/></testsuite>',
                        '<testsuite><testcase status="notrun"/></testsuite>',
                        '<testsuite tests="2"><testcase/></testsuite>',
                        '<testsuites tests="0"><testsuite tests="1"><testcase/></testsuite></testsuites>',
                        '<testsuite><testcase result="suppressed"/></testsuite>',
                        "<testsuite><testcase><failure/></testcase></testsuite>",
                        "<testsuite><testcase><skipped/></testcase></testsuite>",
                        "<testsuite><testcase/><testcase/></testsuite>"):
                with self.subTest(xml=xml), self.assertRaises(ValueError):
                    (root / "junit.xml").write_text(xml)
                    verify(root)
