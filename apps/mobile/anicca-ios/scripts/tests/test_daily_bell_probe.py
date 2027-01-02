"""A sent notice is not proof of a matching, playing recording."""
from pathlib import Path
import runpy
import unittest

PROBE = Path(__file__).resolve().parents[1] / "experience/check-daily-bell.py"


class DailyBellProof(unittest.TestCase):
    def test_two_different_notifications_must_open_and_play_their_own_words(self):
        check = runpy.run_path(str(PROBE))["verify"]
        words = {"worry-1": "First", "common-2": "Second"}
        rows = [dict(word=w, opened=w, body=text, file=f"elder_en_word_{w}.m4a",
                     playing=True, elapsed=0.75, volume=1.0)
                for w, text in words.items()]
        check(rows, list(words.values()), words, "en")
        for bad in [dict(playing=False), dict(elapsed=0), dict(volume=0), dict(opened="common-2"),
                    dict(body="Another sentence"), dict(file=rows[1]["file"]),
                    dict(file="elder_ja_word_worry-1.m4a"), dict(elapsed=float("nan"))]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                check([{**rows[0], **bad}, rows[1]], list(words.values()), words, "en")
        for subset, visible in [(rows[:1], ["First"]), (rows+rows, list(words.values())*2),
                                ([rows[0]] * 2, ["First"] * 2), (rows, ["First", "First"])]:
            with self.assertRaises(ValueError):
                check(subset, visible, words, "en")

    def test_probe_retimes_after_the_home_room_replaces_the_onboarding_schedule(self):
        import shutil
        import tempfile
        scripts = runpy.run_path(str(PROBE))
        base = PROBE.parents[2]
        elder = Path("aniccaios/V13/Elder")
        with tempfile.TemporaryDirectory(prefix="offline-screens.") as tmp:
            root = Path(tmp) / "source"
            for f in [elder / "ElderFirstMinuteView.swift", elder / "ElderRoomView.swift",
                      elder / "ElderVoice.swift", Path("aniccaios/AppDelegate.swift"),
                      Path("aniccaiosUITests/ScreenshotTests.swift")]:
                (root / f).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(base / f, root / f)
            scripts["prepare"](root)
            self.assertNotIn("DailyBellProof.queue()", (root / elder / "ElderFirstMinuteView.swift").read_text())
            room = (root / elder / "ElderRoomView.swift").read_text()
            self.assertEqual(room.count("DailyBellProof.queue()"), 1)
            self.assertLess(room.index("arrive(scenePhase)"), room.index("DailyBellProof.queue()"))
            self.assertIn("DailyBellProof.delivered(", (root / "aniccaios/AppDelegate.swift").read_text())

    def test_missing_receipt_names_the_phase_and_keeps_the_failure_evidence(self):
        import tempfile
        collect = runpy.run_path(str(PROBE))["collect"]
        with tempfile.TemporaryDirectory() as tmp:
            r = Path(tmp)
            (r / "Documents").mkdir()
            (r / "Documents/bell-phase.txt").write_text("selected 2")
            (r / "manifest.json").write_text("[]")
            with self.assertRaisesRegex(ValueError, "selected 2"):
                collect(r, r, r / "result", "ja")
            self.assertFalse((r / "result/proof.json").exists())
