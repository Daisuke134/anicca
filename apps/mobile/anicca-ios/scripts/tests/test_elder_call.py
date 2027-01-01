"""A notification says which day it is, what is left and how long it takes. The server's old line is not received."""
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parents[2] / "aniccaios"
LANGS = ("ja", "en", "es", "fr", "de", "pt-BR", "ko")


class ElderCall(unittest.TestCase):
    def test_every_title_is_short_and_says_what_to_do(self):
        lines = {x["id"]: x for x in json.loads((APP / "V13/Elder/elder-script.json").read_text(encoding="utf-8"))}
        for name in ("morning", "morning.day", "talk", "talk.day", "sit", "sit.day", "minute", "minute.day", "walk", "deed", "aware", "last", "away", "done"):
            for lang in LANGS:
                with self.subTest(name=name, lang=lang):
                    text = lines["ui.call." + name][lang]
                    self.assertLessEqual(len(text), 52)
                    self.assertEqual("{day}" in text, name.endswith(".day"))
                    if name != "done":
                        self.assertRegex(text, r"\d|\{day\}")

    def test_the_approved_titles(self):
        lines = {x["id"]: x for x in json.loads((APP / "V13/Elder/elder-script.json").read_text(encoding="utf-8"))}
        for name, ja, en in (("morning.day", "{day}日目の朝。1分から", "Day {day} is here. Start with 1 minute"),
                             ("aware", "気づきの鐘。10秒でできる", "Noticing bell. It takes 10 seconds"),
                             ("minute.day", "{day}日目の一滴が、まだだよ。1分でできる", "Day {day} still needs its drop. 1 minute"),
                             ("last", "今日は、あと2時間。まだ間に合う", "2 hours left today. There is still time")):
            self.assertEqual((lines["ui.call." + name]["ja"], lines["ui.call." + name]["en"]), (ja, en))

    def test_the_approved_words_for_days_missed(self):
        lines = {x["id"]: x for x in json.loads((APP / "V13/Elder/elder-script.json").read_text(encoding="utf-8"))}
        for name, ja in (("1", "昨日は会えなかったね。今日は、息をひとつだけ、いっしょにしよう。"),
                         ("2", "外に出たかい。歩くあいだに、話をひとつ、してあげよう。"),
                         ("3", "三日たったね。座らなくていい。声だけ、聞いていきなさい。"),
                         ("7", "まだ聞いていない話が、待っているよ。ひとつだけ、聞きにおいで。"),
                         ("30", "また会えたら、うれしい。戸は、開いているよ。")):
            row = lines["ui.push.gone." + name]
            self.assertEqual(row["ja"], ja)
            for lang in LANGS:
                self.assertTrue(0 < len(row[lang]) <= (32 if lang == "ja" else 70), (name, lang, len(row[lang])))

    @unittest.skipUnless(shutil.which("swiftc"), "needs a Swift compiler")
    def test_the_title_follows_the_hour_and_the_day(self):
        code = (APP / "V13/Elder/ElderCall.swift").read_text(encoding="utf-8")
        main = """
import Foundation
enum ElderScript { static func ui(_ id: String) -> String { id } }
enum PracticeProgress { struct Streak { let current: Int; let doneToday: Bool } }
var tokyo = Calendar(identifier: .gregorian)
tokyo.timeZone = TimeZone(identifier: "Asia/Tokyo")!
func at(_ day: Int, _ hour: Int) -> Date { tokyo.date(from: DateComponents(year: 2027, month: 1, day: day, hour: hour))! }
func key(_ work: ElderCall.Work, _ day: Int, _ hour: Int, row: Int = 6, done: Bool = false) -> String {
    ElderCall.key(work, on: at(day, hour), now: at(2, 6), practice: .init(current: row, doneToday: done), calendar: tokyo)
}
func check(_ got: String, _ want: String) { if got != want { print("FAIL", got, want); exit(1) } }
check(key(.talk, 2, 8), "call.morning.day")
check(key(.sit, 2, 8), "call.morning.day")
check(key(.talk, 2, 8, row: 0), "call.morning")
check(key(.talk, 5, 8), "call.morning")            // the count of a later day is not known
check(key(.aware, 2, 12), "call.aware")
check(key(.talk, 2, 12), "call.talk.day")
check(key(.minute, 2, 17), "call.minute.day")
check(key(.sit, 2, 20), "call.minute.day")          // the evening says what is missing, and how long it takes
check(key(.minute, 2, 20, row: 7, done: true), "call.done")
check(key(.sit, 2, 20, row: 7, done: true), "call.done")
check(key(.minute, 3, 20, row: 7, done: true), "call.minute.day")
check(key(.hard, 2, 23), "call.away")
check(ElderCall.work("home.dusk", hour: 17).rawValue, "minute")
check(ElderCall.work("recall.glass", hour: 20).rawValue, "minute")
check(ElderCall.work("bell.taste", hour: 12).rawValue, "aware")
print("ok")
"""
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "main.swift"
            path.write_text(code + main, encoding="utf-8")
            build = subprocess.run(["swiftc", str(path), "-o", tmp + "/call"], capture_output=True, text=True)
            self.assertEqual(build.returncode, 0, build.stderr[-1500:])
            self.assertEqual(subprocess.run([tmp + "/call"], capture_output=True, text=True).stdout.strip(), "ok")

    def test_every_reminder_gets_a_title(self):
        code = (APP / "V13/OnboardingState.swift").read_text(encoding="utf-8")
        for title in ("ElderCall.title(work, on: fire", '"call.last"', '"call.away"'):
            self.assertIn(title, code)

    def test_a_press_starts_the_work_the_title_named(self):
        """Dais, 2027-01-01: the notification has to be the work that opens on the screen."""
        room = (APP / "V13/Elder/ElderRoomView.swift").read_text(encoding="utf-8")
        opened = room.split("private func readOpenedWord()", 1)[1].split("private func markMoneyDay", 1)[0]
        for work, starts in ((".walk", "start(walk)"), (".sit where record.today.minutes == 0", "start(plan())"),
                             (".minute where !record.progress.practice.doneToday", "sitOneMinute()")):
            line = opened.split(f"case {work}:", 1)[1].split("\n", 1)[0]
            self.assertIn(starts, line)
        # "You can come back in 1 minute": one breath, then that one minute.
        self.assertIn("if sits { sitOneMinute() }", room.split("case .backBreath:\n", 1)[1].split("case .hundred", 1)[0])
        self.assertIn("sitsAfterReturn = work == .minute", opened)
        self.assertIn("minutes: 1, full: 1", room)
        # The noon question and the evening question open on the question itself, not on home.
        self.assertIn("act = .asked(", opened)
        self.assertNotIn("act = nil", opened)
        self.assertIn("act = .hard", opened.split("work == .hard", 1)[1].split("return", 1)[0])
        delegate = (APP / "AppDelegate.swift").read_text(encoding="utf-8")
        self.assertLess(delegate.index("ReminderPlanner.openedWork = work"), delegate.index("post(name: ReminderPlanner.openChat"))

    def test_words_opened_by_a_push_are_said(self):
        room = (APP / "V13/Elder/ElderRoomView.swift").read_text(encoding="utf-8")
        asked = room.split("private struct ElderAskedView", 1)[1].split("\nprivate struct ", 1)[0]
        self.assertIn("ElderScript.opening(", asked)
        self.assertIn("ElderVoice.shared.say(opening.id", asked)

    def test_the_day_has_four_bells_and_an_evening_word(self):
        words = (APP / "V13/DailyWords.swift").read_text(encoding="utf-8")
        self.assertIn("[8 * 60, 12 * 60 + 30, 17 * 60, 20 * 60]", words)
        self.assertIn("static let usual = defaults(count: 4)", words)
        planner = (APP / "V13/OnboardingState.swift").read_text(encoding="utf-8")
        self.assertIn('ElderScript.notice("home.dusk")', planner)
        self.assertNotIn("defaults(count: 3)", words.split("struct ElderBellList", 1)[1].split("struct ElderTimesView", 1)[0] + planner)

    def test_the_old_server_line_is_not_received(self):
        service = (APP / "Services/PushTokenService.swift").read_text(encoding="utf-8")
        accepted = service.split("if (200..<300).contains(http.statusCode) {", 1)[1].split("PostHogIdentity", 1)[0]
        self.assertIn("leaveServerPushes()", accepted)   # production never returns profileId, so nothing may wait for it
        self.assertNotIn('if json?["profileId"] is String', service)
        self.assertNotIn("registeredKey", service)       # nothing may claim that the server took over the bells
        for name in ("AppDelegate.swift", "Onboarding/NotificationPermissionStepView.swift", "Views/Feed/SettingsSheet.swift"):
            source = (APP / name).read_text(encoding="utf-8")
            self.assertNotIn(".registerForRemoteNotifications()", source, name)   # one door: PushTokenService.settle()
        self.assertIn("PushTokenService.shared.settle()", (APP / "AppDelegate.swift").read_text(encoding="utf-8"))
        self.assertIn("unregisterForRemoteNotifications", (APP / "Services/PushTokenService.swift").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
