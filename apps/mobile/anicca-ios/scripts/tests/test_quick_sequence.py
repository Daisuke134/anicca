"""No live connection. Verify the sequence contract and reject stale receipts."""
from pathlib import Path
import os
import plistlib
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
    def test_build_marker_must_match_before_simulator_install(self):
        workflow = ROOT.parents[2] / ".github/workflows/ios-chat-outcomes.yml"
        steps = yaml.safe_load(workflow.read_text())["jobs"]["diagnose"]["steps"]
        i, build = next((i, s["run"]) for i, s in enumerate(steps) if "xcodebuild build" in s.get("run", ""))
        self.assertIn('ANICCA_VALIDATION_SHA="$GITHUB_SHA"', build)
        self.assertIn('ANICCA_VALIDATION_RUN="$GITHUB_RUN_ID.$GITHUB_RUN_ATTEMPT"', build)
        self.assertIn("simctl install", steps[i + 1]["run"])
        self.assertIn("AniccaValidationSHA", build)
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            sha = "a1" * 20
            for marker, run, expected, good in (
                (sha, "123.1", "123.1", True), ("b2" * 20, "123.1", "123.1", False),
                (None, "123.1", "123.1", False), (sha, None, "123.1", False),
                (sha, "123.2", "123.1", False), (sha, "124.1", "123.1", False),
                (sha, "0.1", "0.1", False), (sha, "123.01", "123.01", False),
                (sha, "１２.1", "１２.1", False), (sha, "123.0", "123.0", False),
            ):
                plist = root / "dd/Build/Products/Release-iphonesimulator/aniccaios.app/Info.plist"
                plist.parent.mkdir(parents=True, exist_ok=True)
                values = {"AniccaValidationSHA": marker, "AniccaValidationRun": run}
                plist.write_bytes(plistlib.dumps({k: v for k, v in values.items() if v is not None}))
                run_id, attempt = expected.split(".")
                script = 'git() { echo "$GITHUB_SHA"; }\nxcodebuild() { :; }\n' + build
                result = subprocess.run(["/bin/bash", "-e"], input=script, capture_output=True,
                                        text=True, env={"GITHUB_SHA": sha, "RUNNER_TEMP": temp, "PATH": os.environ["PATH"],
                                                        "GITHUB_RUN_ID": run_id, "GITHUB_RUN_ATTEMPT": attempt})
                self.assertEqual(result.returncode == 0, good)
                self.assertEqual("BUILD_OK" in result.stdout, good)

    def test_hosted_chat_always_invokes_the_verifier(self):
        workflow = ROOT.parents[2] / ".github/workflows/ios-chat-outcomes.yml"
        steps = yaml.safe_load(workflow.read_text())["jobs"]["diagnose"]["steps"]
        i, run = next((i, s["run"]) for i, s in enumerate(steps) if "CHAT_START" in s.get("run", ""))
        choose = run[run.index('case "$SCENARIO"'):run.index("esac") + 4]
        invoke = run[run.index('"$py" scripts/run-quick-sequence.py'):].splitlines()[:2]
        for scenario in ("three-replies", "silence-resume"):
            script = ('set -euo pipefail\nSCENARIO=' + scenario +
                      '\npy=echo; udid=fixture; RUNNER_TEMP=fixture\n' + choose + '\n' + '\n'.join(invoke))
            result = subprocess.run(["/bin/bash", "--noprofile", "--norc", "-e", "-o", "pipefail"],
                                    input=script, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0)
            expected = ["scripts/run-quick-sequence.py", "--lang", "en", "--udid", "fixture",
                        "--out", "fixture/chat", "--send-live"]
            if scenario == "silence-resume":
                expected.append("--silence-resume")
            self.assertEqual(result.stdout.split(), expected)
        self.assertIn('test -s "$RUNNER_TEMP/chat/verified.json"', steps[i+1]["run"])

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
            self.assertIn({"assertVisible": {"id": "v13-voice-call"}}, post)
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
            self.assertIn(f'L10n.t("{ja}", "{en}", ko: "', source)

    def test_silence_then_resume_is_separate_from_three_required_replies(self):
        _, steps = yaml.safe_load_all(FLOW.with_name("silence-resume.yaml").read_text())
        self.assertEqual(steps.pop(0), {"assertTrue": "${CONFIRM_SILENCE_RESUME === 'yes'}"})
        quiet = "^Read · giving you space$"
        self.assertIn(quiet[1:-1], (ROOT / "aniccaios/V13/ChatView.swift").read_text())
        self.assertEqual([s["tapOn"] for s in steps if "tapOn" in s], [
            tap for label in ("^Later$", "^Feeling low$") for tap in (
                {"id": "v13-chat-add", "retryTapIfNoChange": False},
                {"id": "v13-quick-reply", "text": label, "retryTapIfNoChange": False})])
        for step in steps:
            self.assertIn(next(iter(step)), {"tapOn", "assertVisible", "assertNotVisible",
                                             "extendedWaitUntil", "takeScreenshot"})
        first, second = [i for i, s in enumerate(steps)
                         if s.get("tapOn", {}).get("id") == "v13-quick-reply"]
        start, passed, resumed = steps[:first], steps[first + 1:second], steps[second + 1:]
        self.assertIn({"assertNotVisible": {"text": quiet}}, start)
        self.assertIn({"assertNotVisible": {"id": "v13-chat-reply"}}, start)
        self.assertIn({"assertNotVisible": {"id": "v13-chat-reply"}}, passed)
        self.assertIn({"assertNotVisible": {"id": "v13-chat-reply", "index": 1}}, resumed)
        for segment, visible in [(passed, {"text": quiet}),
                                 (resumed, {"id": "v13-chat-reply", "text": r"(?s).*\S.*", "index": 0})]:
            self.assertEqual(segment[0], {"extendedWaitUntil": {"visible": visible, "timeout": 25000}})
            for state in ("typing", "offline", "retry"):
                self.assertIn({"assertNotVisible": {"id": "v13-chat-" + state}}, segment)

    def test_silence_evidence_cannot_replace_three_replies(self):
        verify = runpy.run_path(str(SCRIPT))["verify"]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.receipts(root)
            with self.assertRaises(ValueError):
                verify(root, silence=True)
            (root / "turn-1.png").rename(root / "explicit-pass.png")
            (root / "turn-2.png").rename(root / "resumed-reply.png")
            (root / "turn-3.png").unlink()
            with self.assertRaises(ValueError):
                verify(root, silence=True)
            self.junit(root, FLOW.with_name("silence-resume.yaml"))
            self.assertEqual(len(verify(root, silence=True)), 2)
            with self.assertRaises(ValueError):
                verify(root)

    def test_silence_is_english_only_before_simulator_access(self):
        run = subprocess.run([sys.executable, str(SCRIPT), "--lang", "ja", "--udid", "booted",
                              "--out", "/tmp/unused", "--send-live", "--silence-resume"],
                             capture_output=True, text=True)
        self.assertEqual(run.returncode, 2)
        self.assertIn("requires en", run.stderr)

    def junit(self, root, flow):
        header, _ = yaml.safe_load_all(flow.read_text())
        (root / "junit.xml").write_text(
            f'<testsuite tests="1"><testcase name="{header["name"]}" '
            f'file="maestro/manual/{flow.name}" status="SUCCESS"/></testsuite>')

    def test_rejects_unrelated_or_unnamed_success(self):
        verify = runpy.run_path(str(SCRIPT))["verify"]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.receipts(root)
            report = root / "junit.xml"
            valid = report.read_text()
            for xml in (valid.replace("quick-sequence.yaml", "silence-resume.yaml"),
                        valid.replace("Three consecutive", "Other"),
                        valid.replace(' status="SUCCESS"', ''),
                        '<testsuite><testcase/></testsuite>'):
                report.write_text(xml)
                with self.subTest(xml=xml), self.assertRaises(ValueError):
                    verify(root)

    def receipts(self, root):
        self.junit(root, FLOW)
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
