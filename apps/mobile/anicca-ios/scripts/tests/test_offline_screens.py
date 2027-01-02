"""The offline capture never reaches the live chat, and keeps what it took before a failure."""
import json
import re
import runpy
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from uuid import uuid4

APP = Path(__file__).resolve().parents[2]
SCRIPT = APP / "scripts/export-offline-screens.py"
NAMES = runpy.run_path(str(SCRIPT))["NAMES"]
SWIFT = (APP / "aniccaiosUITests/ScreenshotTests.swift").read_text().split("final class OfflineScreensTests", 1)[1]
HEADER = b"\x89PNG\r\n\x1a\n" + struct.pack(">I4sII", 13, b"IHDR", 1290, 2796)


class OfflineScreens(unittest.TestCase):
    def test_voice_start_is_pressed_once_and_leaves_the_start_screen(self):
        start = SWIFT.split('cancelStoreSignIn()', 1)[1].split('shot("01-welcome")', 1)[0]
        self.assertIn('let voiceStart = app.buttons["elder-start-voice"]', start)
        self.assertIn('shot("00-start", settledOn: voiceStart)', start)
        self.assertIn(r'voiceStart.wait(for: \.isHittable', start)
        self.assertNotIn('tap("elder-start-voice")', start)
        self.assertEqual(start.count("voiceStart.tap()"), 1)
        self.assertLess(start.index("voiceStart.tap()"), start.index("voiceStart.waitForNonExistence"))
        self.assertIn('element("elder-tile-aware").waitForExistence', start)

    def test_daily_words_shows_first_bell_and_closes_without_saving(self):
        daily = SWIFT.split('tap("v13-menu-daily")', 1)[1].split('reveal(element("v13-menu-write-review"))', 1)[0]
        for name in ("v13-daily", "v13-daily-bell-0", "v13-daily-save", "v13-daily-close"):
            self.assertIn(f'element("{name}").waitForExistence', daily)
        self.assertNotIn("v13-daily-ai", daily)
        self.assertNotIn('tap("v13-daily-save")', daily)
        self.assertEqual(daily.count('tap("v13-daily-close")'), 1)
        self.assertIn('element("v13-daily").waitForNonExistence', daily)

    @unittest.skipUnless(shutil.which("swift"), "requires Swift")
    def test_first_drop_has_its_own_picture_without_waiting_for_rive(self):
        v13 = APP / "aniccaios/V13"
        lines = json.loads((v13 / "Elder/elder-script.json").read_text())
        face = next(line["face"] for line in lines if line["id"] == "first.drop")
        picture = (v13 / f"Assets.xcassets/v13-{face}.imageset/v13-{face}.png").read_bytes()
        self.assertEqual(face, "excited")
        self.assertTrue(picture and picture in (v13 / "anicca_mascot.riv").read_bytes(),
                        "The instant picture must match the elder in Rive.")
        art = (v13 / "Elder/ElderArt.swift").read_text().split("struct ElderFace:", 1)[1]
        state = art[art.index("var state:"):art.index("var body:")]
        swift = f'''
        struct Face {{
            let face: String
            let lineID: String?
            {state}
        }}
        for line in ["first.drop", "jar.seven", nil] {{
            print(Face(face: "{face}", lineID: line).state ?? -1)
        }}
        '''
        result = subprocess.run(["swift", "-"], input=swift, text=True, check=True, capture_output=True)
        self.assertEqual(result.stdout.splitlines(), ["-1", "4", "4"])

    def test_acknowledgement_opens_the_jar_once_when_tappable(self):
        step = SWIFT.split('tap("elder-deed-ok")', 1)[1].split('tap("elder-close")', 1)[0]
        self.assertNotIn('tap("elder-jar")', step)
        self.assertEqual(step.count("jar.tap()"), 1)
        ordered = ['let jar = element("elder-jar")', "jar.waitForExistence",
                   r"jar.wait(for: \.isEnabled", r"jar.wait(for: \.isHittable", "jar.tap()",
                   'element("elder-jar-days").waitForExistence', 'element("elder-close").waitForExistence',
                   'XCTAssertFalse(element("elder-week-deed-give").exists']
        for token in ordered:
            self.assertIn(token, step)
        self.assertEqual([step.index(t) for t in ordered], sorted(step.index(t) for t in ordered))

    def test_weekly_deeds_are_photographed_after_reporting_the_deed(self):
        after = SWIFT.split('tap("elder-deed-confirm")', 1)[1].split('tap("elder-close")', 1)[0]
        self.assertIn('shot("08-jar", settledOn:', after)
        self.assertIn('["give", "keep", "grow"]', after)

    def test_help_reachable_from_the_menu_and_relief_without_calling(self):
        self.assertIn('checkHelp(capture: "13-help")', SWIFT)
        self.assertIn('checkHelp(capture: nil)', SWIFT.split('tap("elder-relief-next")', 1)[1])
        self.assertIn('tap("v13-menu-help")', SWIFT)
        self.assertIn('v13-crisis-line', SWIFT)
        self.assertIn('v13-crisis-directory', SWIFT)
        self.assertNotIn('tap("v13-crisis-', SWIFT)

    def test_forgetting_keeps_the_learned_screen_open(self):
        learned = SWIFT.split('tap("v13-menu-learned")', 1)[1].split('tap("v13-menu-close")', 1)[0]
        self.assertNotIn("tapElement(forget)", learned)
        self.assertNotIn("coordinate(", learned)
        self.assertEqual(learned.count("forget.tap()"), 1)
        steps = [
            'app.buttons.matching(identifier: "elder-forget-hard")', 'list.swipeUp()',
            'detail.waitForExistence', r'forget.wait(for: \.isEnabled', r'forget.wait(for: \.isHittable',
            'let before = forgetIDs()', 'targets.count == 1', 'before.count > 1',
            'Self.learnedRowVisible(', 'shot("14-learned", settledOn: forget)',
            'position(detail) == card', 'position(forget) == button', 'position(close) == footer',
            'forget.isHittable', 'forget.tap()', 'forget.waitForNonExistence', 'detail.waitForNonExistence',
            'close.exists', 'close.isHittable', 'forgetIDs() == before.filter', 'tap("elder-close")',
        ]
        self.assertIn('"es": "Mañana:"', learned)
        for step in steps:
            self.assertIn(step, learned)
            learned = learned.split(step, 1)[1]

    @unittest.skipUnless(shutil.which("swift"), "requires Swift")
    def test_learned_row_must_be_visible_beside_its_button(self):
        method = SWIFT.split("private static func learnedRowVisible", 1)[1].split("\n    }", 1)[0]
        swift = """
import Foundation
#if canImport(CoreGraphics)
import CoreGraphics
#endif
func learnedRowVisible""" + method + """
}
let viewport = CGRect(x: 20, y: 60, width: 390, height: 750)
let footer = CGRect(x: 20, y: 828, width: 390, height: 55)
let card = CGRect(x: 20, y: 690, width: 338, height: 90)
let button = CGRect(x: 366, y: 713, width: 44, height: 44)
func visible(_ row: CGRect, _ control: CGRect, _ back: CGRect) -> Bool {
    learnedRowVisible(card: row, button: control, viewport: viewport, footer: back)
}
precondition(visible(card, button, footer))
precondition(!visible(card.offsetBy(dx: 0, dy: 100), button, footer))
precondition(!visible(card.offsetBy(dx: 0, dy: -120), button, footer))
precondition(!visible(card, button.offsetBy(dx: 0, dy: 110), footer))
precondition(!visible(card, button, footer.offsetBy(dx: 0, dy: -100)))
"""
        subprocess.run(["swift", "-"], input=swift, text=True, check=True)

    def test_capture_waits_for_the_teaching_source(self):
        told = SWIFT.split('if scene == "told" {', 1)[1].split('let ends =', 1)[0]
        self.assertIn("source.waitForExistence", told)
        self.assertIn('shot("76-told-source", settledOn: source)', told)

    def test_capture_waits_for_the_new_state_only_on_static_screens(self):
        self.assertIn('shot("05-home", settledOn: element("elder-main"))', SWIFT)
        noticed = SWIFT.split('tap("elder-tile-aware")', 1)[1].split('shot("06-noticed"', 1)[0]
        self.assertIn("label ENDSWITH ' 2'", noticed)
        self.assertIn('shot("06-noticed", settledOn: noticed)', SWIFT)
        self.assertIn('shot("74-share-sheet", settledOn: sheet.descendants(matching: .button).firstMatch)', SWIFT)
        self.assertIn('shot("10-drop")', SWIFT)

    def test_counted_practice_walk_uses_a_breath_at_night(self):
        self.assertIn('ElderFirstMinute.pass(app, worryID: "elder-pick-work")', SWIFT)
        self.assertIn('tap("elder-sit-tap")', SWIFT)

    def test_reveal_keeps_the_tap_below_the_menu_header(self):
        # 430x932 English capture: Daily word was behind the sheet header.
        top = int(re.search(r"sheetHeader: CGFloat = (\d+)", SWIFT).group(1))
        self.assertIn("clear ? Self.sheetHeader : 0", SWIFT)
        self.assertLess(41.3 + 52 / 2, top)
        self.assertGreaterEqual(top, 83 + 36)
        self.assertLess(top, 228 + 66.7 / 2)
        self.assertIn("guard isOnScreen(frame), frame.midY > app.frame.minY + Self.sheetHeader else", SWIFT)

    def test_the_test_and_the_export_name_the_same_screens(self):
        self.assertEqual(tuple(re.findall(r'"(\d\d-[a-z-]+)"', SWIFT)), NAMES)

    def test_sermon_end_notes_have_named_screens_and_a_positive_control(self):
        script = json.loads((APP / "aniccaios/V13/Elder/elder-script.json").read_text())
        names = ("60-guest", "61-chou", "62-yoru", "63-arrows")
        for name in names:
            with self.subTest(name=name):
                prefix = "sermon." + name[3:] + "."
                refs = [line["ref"] for line in script if line["id"].startswith(prefix)]
                self.assertTrue(refs)
                self.assertEqual(refs[-1], "SN 36.6" if name == "63-arrows" else "")
                self.assertIn(name, NAMES)

    def test_a_stall_before_the_first_screen_is_tried_again(self):
        """The picture taken as proof of a failure is not a screen of the app."""
        script = (APP / "scripts/capture-offline-screens.sh").read_text()
        count = next(line.strip() for line in script.splitlines() if line.strip().startswith("pictures="))
        with tempfile.TemporaryDirectory() as folder:
            for names, expected in [((), "0"), (("failure-screen",), "0"), (("00-start", "failure-screen"), "1")]:
                items = [{"suggestedHumanReadableName": f"{n}_0_{uuid4()}.png", "exportedFileName": f"{n}.png"} for n in names]
                (Path(folder) / "manifest.json").write_text(json.dumps([{"attachments": items}], indent=2))
                for n in names: (Path(folder) / f"{n}.png").touch()
                out = subprocess.run(["bash", "-euo", "pipefail", "-c", f'run="{folder}"; {count}; echo "$pictures"'],
                                     capture_output=True, text=True)
                self.assertEqual(out.stdout.strip(), expected, names)

    def test_nothing_reaches_a_server(self):
        self.assertIn('launchEnvironment["V13_MANAGER_BASE_URL"] = "offline-screens"', SWIFT)
        self.assertNotIn("-uiTesting", SWIFT)  # would share one backend identity
        script = (APP / "scripts/capture-offline-screens.sh").read_text()
        self.assertIn("INFOPLIST_KEY_ANICCA_PROXY_BASE_URL=http://127.0.0.1:9", script)
        self.assertIn("-configuration Release", script)

    def test_only_a_run_without_any_picture_is_repeated_once(self):
        script = (APP / "scripts/capture-offline-screens.sh").read_text()
        self.assertIn("for attempt in 1 2; do", script)
        self.assertIn("[[ $code != 0 && $pictures == 0 && $attempt == 1 ]] || break", script)
        self.assertEqual(subprocess.run(["bash", "-n", APP / "scripts/capture-offline-screens.sh"]).returncode, 0)

    def test_scrolled_reflection_rows_stay_below_the_clock(self):
        view = (APP / "aniccaios/V13/MainTabsView.swift").read_text().split('"v13-practice-title"', 1)[1]
        self.assertIn(".safeAreaInset(edge: .top, spacing: 0)", view.split(".background(Theme.bg.ignoresSafeArea())", 1)[0])

    def run_export(self, names, code, summary, lang="ja"):
        with tempfile.TemporaryDirectory() as base:
            folder = Path(base) / "in"
            folder.mkdir()
            assets = []
            for name in names:
                file = folder / f"{uuid4()}.png"
                file.write_bytes(HEADER + name.encode())
                assets.append({"suggestedHumanReadableName": f"{name}_0_{uuid4()}.png", "exportedFileName": file.name})
            (folder / "manifest.json").write_text(json.dumps([{"attachments": assets}]))
            report = Path(base) / f"{lang}.json"
            report.write_text(json.dumps(summary))
            out = Path(base) / lang
            run = subprocess.run([sys.executable, SCRIPT, folder, out, report, code], capture_output=True, text=True)
            return run, sorted(p.stem for p in out.iterdir())

    def test_a_full_pass(self):
        run, kept = self.run_export(NAMES, "0", {"passedTests": 1, "failedTests": 0})
        self.assertEqual((run.returncode, kept), (0, sorted(NAMES)), run.stdout)

    def test_only_languages_with_long_talks_require_the_two_long_screens(self):
        short = tuple(n for n in NAMES if n not in ("98-long", "99-long-talk"))
        self.assertEqual(len(short), len(NAMES) - 2)
        passed = {"passedTests": 1, "failedTests": 0}
        for lang in ("ko", "es", "fr", "de", "pt-BR"):
            with self.subTest(lang=lang):
                run, kept = self.run_export(short, "0", passed, lang)
                self.assertEqual(run.returncode, 0, run.stdout)
                self.assertEqual(kept, sorted(short))
                self.assertIn(f"all {len(short)} native screens captured", run.stdout)
        for lang in ("ja", "en"):
            with self.subTest(lang=lang):
                run, _ = self.run_export(short, "0", passed, lang)
                self.assertEqual(run.returncode, 1)
                self.assertIn("missing: 98-long, 99-long-talk", run.stdout)
        run, _ = self.run_export(short[1:], "0", passed, "ko")
        self.assertEqual(run.returncode, 1)
        self.assertIn("missing: 00-start", run.stdout)
        run, _ = self.run_export(short, "65", {"passedTests": 0, "failedTests": 1}, "ko")
        self.assertEqual(run.returncode, 1)

    def test_the_walk_checks_the_long_talk_menu_before_opening_any_long_scene(self):
        self.assertIn('let hasLongTalks = lang == "ja" || lang == "en"', SWIFT)
        self.assertIn('XCTAssertEqual(element("v13-menu-long").exists, hasLongTalks', SWIFT)
        walk = SWIFT.split("for (name, ready) in later {", 1)[1].split("openScene(scene)", 1)[0]
        self.assertIn('if scene == "long" && !hasLongTalks { continue }', walk)

    def test_a_failure_keeps_earlier_screens_and_names_the_reason(self):
        run, kept = self.run_export(NAMES[:3], "65", {"passedTests": 0, "failedTests": 1,
                                                       "testFailures": [{"failureText": "Daily words\ndid not open."}]})
        self.assertEqual((run.returncode, kept), (1, sorted(NAMES[:3])))
        self.assertIn(f"missing: {', '.join(NAMES[3:])}", run.stdout)
        self.assertNotIn("Daily words", run.stdout)  # the runner prints assertion lines, not raw text

    def test_a_failure_keeps_the_last_screen_apart_from_the_named_ones(self):
        run, kept = self.run_export(NAMES[:2] + ("failure-screen",), "65", {"passedTests": 0, "failedTests": 1})
        self.assertEqual((run.returncode, kept), (1, sorted(NAMES[:2] + ("failure-screen",))))
        self.assertIn('screen.name = "failure-screen"', SWIFT)

    def test_a_missing_screen_fails_even_when_the_test_passed(self):
        run, _ = self.run_export(NAMES[1:], "0", {"passedTests": 1, "failedTests": 0})
        self.assertEqual(run.returncode, 1)


if __name__ == "__main__":
    unittest.main()
