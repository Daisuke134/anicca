"""Validate partial native export contracts with synthetic PNG headers only."""
import contextlib
import importlib.util
import io
import json
import struct
import tempfile
import unittest
import uuid
from pathlib import Path

APP = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("ja_recovery", APP / "scripts/export-ja-recovery.py")
recovery = importlib.util.module_from_spec(spec)
spec.loader.exec_module(recovery)


class JARestore(unittest.TestCase):
    def test_partial_safe_metadata_and_exact_five(self):
        header = b"\x89PNG\r\n\x1a\n" + struct.pack(">I4sII", 13, b"IHDR", 1290, 2796)
        cases = ["valid", "partial", "duplicate", "wrong", "symlink", "escape", "raw-error",
                 "wrong-test-count", "optional-absent"]
        for case in cases:
            with self.subTest(case=case), tempfile.TemporaryDirectory() as d:
                root = Path(d)
                src = root / "src"
                src.mkdir()
                out = root / "ja"
                assets = []
                for name in (*recovery.OPTIONAL, *recovery.NAMES):
                    f = src / (str(uuid.uuid4()) + ".png")
                    f.write_bytes(header)
                    assets.append({"suggestedHumanReadableName": name + "_1_" + str(uuid.uuid4()) + ".png",
                                   "exportedFileName": f.name})
                if case == "partial":
                    assets = assets[:-2]
                if case == "optional-absent":
                    assets = assets[1:]
                if case == "duplicate":
                    assets.append(assets[0].copy())
                if case == "wrong":
                    (src / assets[0]["exportedFileName"]).write_bytes(b"bad")
                if case == "symlink":
                    f = src / assets[0]["exportedFileName"]
                    f.unlink()
                    f.symlink_to(src / assets[1]["exportedFileName"])
                if case == "escape":
                    assets[0]["exportedFileName"] = "../outside.png"
                for name in ("startup-clear", "UNRECOGNIZED-SYNTHETIC-STRING"):
                    assets.append({"suggestedHumanReadableName": "qa-stage-" + name + "_1_" + str(uuid.uuid4()) + ".txt",
                                   "exportedFileName": "not-used"})
                (src / "manifest.json").write_text(json.dumps([{"attachments": assets}]))
                summary = root / "summary.json"
                summary.write_text(json.dumps({"passedTests": 2 if case == "wrong-test-count" else 1,
                                               "failedTests": 1 if case == "raw-error" else 0,
                                               "testFailures": [{"failureText": "UNRECOGNIZED-SYNTHETIC-STRING"}]}))
                text = io.StringIO()
                with contextlib.redirect_stdout(text):
                    code = recovery.main(str(src), str(out), str(summary), "65" if case == "partial" else "0")
                self.assertEqual(code == 0, case in ["valid", "optional-absent"])
                self.assertNotIn("UNRECOGNIZED-SYNTHETIC-STRING", text.getvalue())
                if case in ["duplicate", "wrong", "symlink", "escape"]:
                    self.assertFalse(out.exists())
                else:
                    self.assertIn("startup-clear", text.getvalue())
                if case == "partial":
                    self.assertEqual(len(list(out.iterdir())), len(recovery.NAMES) + len(recovery.OPTIONAL) - 2)

    def test_qa_job_isolated_and_no_send(self):
        script = (APP / "scripts/capture-ja-recovery.sh").read_text()
        self.assertIn("TEST_RUNNER_ANICCA_LISTING_MODE=no-send", script)
        self.assertIn("http://127.0.0.1:9", script)
        self.assertIn("export-ja-recovery.py", script)
        workflow = (APP.parents[2] / ".github/workflows/anicca-v13-live-capture.yml").read_text()
        job = workflow.split("  ja-offline-recovery:", 1)[1]
        self.assertIn("r02-qa-gallery-1.12.8-202612241450-ja-r5", job)
        self.assertIn("807a6f920844294cd56993d02ec32c3cadc89eabccc3d708a8cae1d2655fa668", job)
        self.assertNotIn("secrets.", job)

    def test_en_interview_only_contract(self):
        self.assertIn("20-interview", recovery.NAMES)
        self.assertNotIn('tap(element("v13-ivtab-start"))', (APP / "aniccaiosUITests/ScreenshotTests.swift").read_text())
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            assets = []
            for name in ("15-chat-landing", "20-interview"):
                f = root / (str(uuid.uuid4()) + ".png")
                f.write_bytes(b"\x89PNG\r\n\x1a\n" + struct.pack(">I4sII", 13, b"IHDR", 1290, 2796))
                assets.append({"suggestedHumanReadableName": name + "_1_" + str(uuid.uuid4()) + ".png",
                               "exportedFileName": f.name})
            (root / "manifest.json").write_text(json.dumps([{"attachments": assets}]))
            summary = root / "summary.json"
            summary.write_text(json.dumps({"passedTests": 1, "failedTests": 0}))
            self.assertEqual(recovery.main(str(root), str(root / "en"), str(summary), "0", "en"), 0)
            self.assertEqual(sorted(x.name for x in (root / "en").iterdir()), ["15-chat-landing.png", "20-interview.png"])
