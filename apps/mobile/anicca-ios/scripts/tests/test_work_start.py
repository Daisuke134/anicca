"""Exercise the view's start and stop code with an isolated, in-memory sitting registry."""
from pathlib import Path
import shutil
import subprocess
import unittest

ELDER = Path(__file__).resolve().parents[2] / "aniccaios/V13/Elder"


class WorkStart(unittest.TestCase):
    @unittest.skipUnless(shutil.which("swift"), "needs Swift")
    def test_first_sound_starts_one_real_sitting(self):
        work = (ELDER / "ElderWorks.swift").read_text()
        record = (ELDER / "ElderRecord.swift").read_text()

        def between(source, left, right):
            start = source.index(left)
            return source[start:source.index(right, start)]

        code = """
import Foundation
enum ChatClient { typealias Owner = String; static var owner = "a"; static func currentOwner() -> String? { owner } }
class AppState { static let shared = AppState(); var chatGeneration = UUID() }
class ElderRecord {
    static var changes = 0
    static func remember(_ change: (inout Int) -> Void) { changes += 1 }
""" + between(record, "private struct Sitting", "/// 修行を一つ終えた") + """
}
extension Int {
    func beginSitting(at: Date) {}
    func cancelSitting(at: Date) {}
}
class PracticeSync {
    static let shared = PracticeSync()
    func workConsent() -> Bool { true }
    var events = [(Date, Int, Bool)]()
    func recordWork(_ allowed: Bool, id: UUID?, kind: String, start: Date, seconds: Int, completed: Bool, reactions: [Int?]) {
        events.append((start, seconds, completed))
    }
}
class ElderVoice { static let shared = ElderVoice(); func drop() {} }
func CACurrentMediaTime() -> Double { 100 }
class Work {
    var begun = 0.0, workConsent = false, sittingID: UUID?, session: UUID?, listens = true, rung = 0
    var beats: Work { self }; var notices: Work { self }; var plan: Work { self }
    var kind = "beat", reactionMS: [Int?] = []
    func shouldPlay(_ index: Int, at: Double) -> Bool { true }
    func speeds(_ count: Int) -> [Int?] { [] }
    enum Phase { case running, done }
    var phase = Phase.running
""" + "".join(line.replace("@State private ", "") + "\n" for line in work.splitlines() if "@State private var startOnFirstBeat" in line) + """
    func prepare() {
""" + between(work, "let preparation =", "phase = .running") + """
        session = sittingID
    }
    func sound() {
        let now = 0.0, total = 60.0, beat = 0
        for _ in 0..<1 {
""" + between(work, "guard now < total else { break }", "beatOnce()") + """
        }
        rung += 1
    }
    func end(_ seconds: Int, _ reachedEnd: Bool) {
""" + between(work, "guard let start = ElderRecord.endSitting", "phase = notices.returns") + """
    }
}
let sync = PracticeSync.shared
let cancelled = Work()
cancelled.prepare()
cancelled.end(0, false)
cancelled.sound()
print("cancel", ElderRecord.changes, sync.events.count)
for change in ["owner", "generation"] {
    let w = Work()
    w.prepare()
    if change == "owner" { ChatClient.owner += "b" } else { AppState.shared.chatGeneration = UUID() }
    w.sound()
    w.end(30, true)
}
print("changed", ElderRecord.changes, sync.events.count)
for (seconds, done) in [(0, false), (31, false), (60, true)] {
    let w = Work()
    w.prepare()
    let before = Date()
    w.sound()
    let after = Date()
    w.sound()
    precondition(w.session == w.sittingID)
    w.end(seconds, done)
    w.end(seconds, done)
    let event = sync.events.last!
    print(event.0 >= before && event.0 <= after, event.1, event.2, sync.events.count, ElderRecord.activeStarts.count)
}
let w = Work()
w.listens = false
w.prepare()
print("immediate", ElderRecord.activeStarts.count)
"""
        result = subprocess.run(["swift", "-"], input=code, text=True, capture_output=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr[:1200])
        self.assertEqual(result.stdout.splitlines(), [
            "cancel 0 0", "changed 0 0", "true 0 false 1 0", "true 31 false 2 0",
            "true 60 true 3 0", "immediate 1",
        ])


if __name__ == "__main__":
    unittest.main()
