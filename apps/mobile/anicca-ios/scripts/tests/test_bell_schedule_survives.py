"""The elder's bells must stay scheduled: an auth change or an unknown owner must not leave zero bells."""
from pathlib import Path
import subprocess
import tempfile
import unittest

APP = Path(__file__).resolve().parents[2] / "aniccaios"


class BellScheduleSurvives(unittest.TestCase):
    def setUp(self):
        self.planner = (APP / "V13/OnboardingState.swift").read_text()
        self.delegate = (APP / "AppDelegate.swift").read_text()

    def test_auth_change_reschedules_instead_of_clearing(self):
        observer = self.planner.split("private static let observer", 1)[1].split(".sink", 1)[0]
        self.assertNotIn("map { _ in 0 }", observer)
        self.assertIn("authStatus.removeDuplicates().dropFirst()\n        .map { _ in windowDays }", observer)

    def test_unknown_owner_keeps_pending_bells(self):
        body = self.planner.split("private static func replace(days: Int)", 1)[1]
        guard = body.index("guard expectedOwner != nil else { continue }")
        removal = body.index("center.removePendingNotificationRequests(withIdentifiers: ours)")
        self.assertLess(guard, removal)

    def test_provisional_permission_still_gets_bells(self):
        self.assertIn("[.authorized, .provisional, .ephemeral].contains(settings.authorizationStatus)", self.planner)

    def test_foreground_reschedules_bells(self):
        active = self.delegate.split("func applicationDidBecomeActive", 1)[1].split("\n    }", 1)[0]
        self.assertIn("ReminderPlanner.scheduleNextDays()", active)

    def body(self, start, end):
        start = self.planner.index(start)
        return self.planner[start:self.planner.index(end, start)]

    def test_phone_stays_awake_until_the_bells_are_back(self):
        """Removing and adding are two steps. A phone asleep between them is left without a bell."""
        body = self.body("private static func replace(days: Int)", "static func logDeliveredOnOpen")
        self.assertLess(body.index("beginBackgroundTask("), body.index("center.removePendingNotificationRequests"))
        self.assertIn("letSleep()", body.split("defer {", 1)[1].split("}", 1)[0])
        self.assertLess(body.index("kept.sorted { $0.0 < $1.0 }"), body.index("for (fire, notification) in planned"))

    def test_noticed_from_the_lock_screen_waits_for_the_new_bells(self):
        """iOS puts the app to sleep as soon as the answer returns. Runs the real button code."""
        source = """
import Foundation
enum ElderCall { enum Work { case sit } }
enum BellAction { case noticed, later, fewer }
struct Memory { mutating func answer(_ at: Date, minute: Int) {} }
struct Day { var aware: Int? }
enum ElderRecord {
    static func remember(_ change: (inout Memory) -> Void) {}
    static func practice(_ change: (inout Day) -> Void) -> Bool { true }
    static func rememberMoment(own: Bool) {}
}
enum V13Analytics { enum P { case aware }; static func practiced(_ p: P, by: String) {} }
@MainActor final class DecisionRecorder { static let shared = DecisionRecorder(); func account() -> String? { "A" } }
@MainActor enum Planner {
    static let windowDays = 14
    static var pending = ["old"]
    static func isMine(_ id: String) -> Bool { true }
    static func skipNextAway() async {}
    static func scheduleNextDays() { Task { await replace(days: windowDays) } }
    static func replace(days: Int) async {
        pending = []
        await Task.yield()
        try? await Task.sleep(nanoseconds: 20_000_000)
        pending = ["new"]
    }
""" + self.answer() + """
}
@MainActor func run() async {
    await Planner.answerBell(.noticed, id: "x", text: "", deliveredAt: Date())
    precondition(Planner.pending == ["new"], "asleep with no bells")
}
await run()
"""
        self.swift(source)

    def test_days_away_call_at_the_time_the_person_last_practised(self):
        """A time set by hand wins, then the person's own practice time; only someone who never practised gets the shared time."""
        line = next(l for l in self.planner.splitlines() if "let personal = " in l)
        self.assertIn("saved?.own == nil", line)
        self.assertIn("memory.practised.map { ElderPath.practiceBell($0.minute) }", line)
        self.assertIn("minute: personal ?? words.minutes.first ?? 480, own: saved?.own != nil || personal != nil", self.planner)

    def answer(self):
        """The button code without its one-hour-later branch, which test_reminder_chat_return.py runs."""
        code = self.body("    @MainActor static func answerBell(", "    struct DeliveredWord")
        later = code.index("        if action == .later {")
        return code[:later] + code[code.index("        let minute = calendar.component"):]

    def swift(self, source):
        with tempfile.TemporaryDirectory() as folder:
            script = Path(folder) / "main.swift"
            script.write_text(source)
            subprocess.run(["swiftc", str(script), "-o", str(Path(folder) / "run")], check=True)
            subprocess.run([str(Path(folder) / "run")], check=True)


if __name__ == "__main__":
    unittest.main()
