"""The call before a meeting: off until the person turns it on, and the calendar stays on the phone."""
import json
import plistlib
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parents[2] / "aniccaios"
CODE = (APP / "V13/Elder/ElderBefore.swift").read_text(encoding="utf-8")
LANGS = ("ja", "en", "es", "fr", "de", "pt-BR", "ko")


class ElderBefore(unittest.TestCase):
    def test_it_reads_the_calendar_only_after_the_person_turned_it_on(self):
        plan = CODE.split("static func replan()")[1].split("@MainActor")[0]
        self.assertLess(plan.index("guard isOn"), plan.index("EKEventStore()"))
        self.assertIn("ElderBefore.set(on)", (APP / "V13/MenuSheet.swift").read_text(encoding="utf-8"))

    def test_it_never_reads_who_or_what_and_sends_nothing(self):
        for word in ("URLSession", "event.title", ".notes", ".location", "PostHog", ".name", ".url", "emailAddress"):
            self.assertNotIn(word, CODE)
        # The guest list is opened for one thing: did this person say no.
        self.assertEqual(CODE.count(".attendees"), 1)
        self.assertIn("$0.isCurrentUser && $0.participantStatus == .declined", CODE)

    def test_one_meeting_rings_once_at_its_own_hour(self):
        """Three callers can ask for a new plan at the same moment; a phone can change time zone after it."""
        self.assertIn("guard !planning else { again = true; return }", CODE)
        self.assertNotIn("UUID()", CODE)
        self.assertIn("String(Int(meeting.start.timeIntervalSince1970))", CODE)
        self.assertIn("parts.timeZone = calendar.timeZone", CODE)
        adding = CODE.split("for meeting in calls(", 1)[1]
        self.assertLess(adding.index("guard !again, isOn, owner =="), adding.index("center.add("))

    def test_the_words_are_in_every_language(self):
        lines = {x["id"]: x for x in json.loads((APP / "V13/Elder/elder-script.json").read_text(encoding="utf-8"))}
        for lang in LANGS:
            for name in ("bell.before", "ui.before", "ui.before.note", "ui.before.why", "ui.before.breathed", "ui.before.wrong"):
                with self.subTest(name=name, lang=lang):
                    self.assertTrue(lines[name][lang].strip())
            self.assertIn("{time}", lines["ui.before.why"][lang])

    def test_the_permission_is_explained_in_every_language(self):
        info = plistlib.loads((APP / "Info.plist").read_bytes())
        for key in ("NSCalendarsUsageDescription", "NSCalendarsFullAccessUsageDescription"):
            self.assertTrue(info[key])
            for lang in LANGS:
                text = (APP / f"Resources/{lang}.lproj/InfoPlist.strings").read_text(encoding="utf-8")
                self.assertRegex(text, rf'"{re.escape(key)}" = ".+";')

    def test_the_words_after_the_answer_say_what_will_happen(self):
        """Approved words: "I will come at this time next Monday too." Said only when that meeting is in the calendar."""
        rows = {x["id"]: x for x in json.loads((APP / "V13/Elder/elder-script.json").read_text(encoding="utf-8"))}
        self.assertEqual(rows["ui.before.again"]["ja"], "矢が来る前に、気づいたね。次の{day}も、この時間に来よう。")
        self.assertEqual(rows["ui.before.mute"]["ja"], "違ったか。教えてくれて、よかった。{day}のこの時間は、そっとしておこう。")
        for key in ("ui.before.again", "ui.before.noticed", "ui.before.mute"):
            for lang in LANGS:
                self.assertEqual("{day}" in rows[key][lang], key != "ui.before.noticed", (key, lang))
        answer = CODE.split("static func answer(", 1)[1]
        self.assertIn("await plan()", answer.split("case .breathed:", 1)[1].split("case .wrong:", 1)[0])
        self.assertIn("isPlanned(", answer)

    @unittest.skipUnless(shutil.which("swiftc"), "needs a Swift compiler")
    def test_the_hour_that_helped_is_kept(self):
        calls = CODE[CODE.index("    static func slot("):CODE.index("    /// 入れる時だけ")]
        main = """
import Foundation
struct Meeting: Equatable { let start: Date }
let most = 3, lead: TimeInterval = 300
""" + calls.replace("static func", "func") + """
var cal = Calendar(identifier: .gregorian); cal.timeZone = TimeZone(identifier: "Asia/Tokyo")!
func at(_ day: Int, _ hour: Int) -> Date { cal.date(from: DateComponents(year: 2027, month: 1, day: day, hour: hour))! }
let all = [at(5, 9), at(6, 9), at(7, 9), at(11, 9), at(11, 14)].map { Meeting(start: $0) }
let plain = calls(all, muted: [], now: at(4, 9), calendar: cal)
precondition(plain.map { $0.start } == [at(5, 9), at(6, 9), at(7, 9)])
let kept = calls(all, muted: [], kept: [slot(at(4, 14), cal)], now: at(4, 14), calendar: cal)
precondition(kept.map { $0.start } == [at(5, 9), at(6, 9), at(11, 14)], "next Monday at two is kept, not crowded out")
precondition(calls(all, muted: [slot(at(4, 14), cal)], kept: [slot(at(4, 14), cal)], now: at(4, 14), calendar: cal).contains { $0.start == at(11, 14) } == false)
print("ok")
"""
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "main.swift"
            path.write_text(main, encoding="utf-8")
            build = subprocess.run(["swiftc", str(path), "-o", tmp + "/before"], capture_output=True, text=True)
            self.assertEqual(build.returncode, 0, build.stderr[-1500:])
            self.assertEqual(subprocess.run([tmp + "/before"], capture_output=True, text=True).stdout.strip(), "ok")

    def test_the_sixty_four_notifications_are_not_passed(self):
        code = (APP / "V13/OnboardingState.swift").read_text(encoding="utf-8")
        planned = int(re.search(r"max\(0, (\d+) - calls\.count\)", code).group(1))
        most = int(re.search(r"static let most = (\d+)", CODE).group(1))
        # the last call of the day and the renewal notice take one each
        self.assertLessEqual(planned + 1 + 1 + most, 64)


if __name__ == "__main__":
    unittest.main()
