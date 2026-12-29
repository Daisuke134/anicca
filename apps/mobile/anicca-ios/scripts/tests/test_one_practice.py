"""Compile the actual Foundation model and use only synthetic dates and choices."""
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[2] / "aniccaios/V13/Elder/OnePractice.swift"

HARNESS = r'''
import Foundation

let start = Date(timeIntervalSince1970: 1772904600.25)
func at(_ day: Int, _ seconds: Double = 0) -> Date {
    start.addingTimeInterval(Double(day) * 86400 + seconds)
}

var clock = OnePractice(goal: .aware, now: start) { true }
precondition(clock.markShown(id: clock.id, day: 0, now: start))
precondition(clock.answer(.yes, id: clock.id, day: 0, now: at(1, 1)))
let confirmed = OnePractice.Summary(ended: 1, shown: 1, answered: 1, achieved: 1)
precondition(clock.summary(cue: true, at: at(1, 1)) == confirmed)
let sameDay = clock.summary(cue: true, at: at(1))
let earlier = clock.summary(cue: true, at: start)
precondition(clock.cueDay(at: at(1)) == nil && !clock.markShown(id: clock.id, day: 1, now: at(1)))
precondition(!clock.answer(.no, id: clock.id, day: 0, now: at(1)))
let stopped = clock.setPaused(true, id: clock.id, now: start)
if sameDay != confirmed || earlier != confirmed || !stopped {
    print(sameDay, earlier, "paused", stopped)
    exit(1)
}
clock = try JSONDecoder().decode(OnePractice.self, from: JSONEncoder().encode(clock))
precondition(clock.updatedAt == at(1, 1))
precondition(clock.isValid && clock.paused && clock.summary(cue: true, at: start) == confirmed)
precondition(!clock.setPaused(false, id: clock.id, now: at(1)))
precondition(clock.setPaused(false, id: clock.id, now: at(1, 1)))
precondition(!clock.answer(.no, id: clock.id, day: 0, now: at(1, 1)))
precondition(clock.cueDay(at: at(1, 1)) == 1 && clock.isValid)
precondition(clock.answer(.yes, id: clock.id, day: 2, now: at(3, 1)))
precondition(clock.questionDay(at: at(2)) == nil && !clock.answer(.yes, id: clock.id, day: 1, now: at(2)))

var restart = OnePractice(goal: .aware, now: start) { true }
precondition(restart.setPaused(true, id: restart.id, now: start))
restart = try JSONDecoder().decode(OnePractice.self, from: JSONEncoder().encode(restart))
precondition(restart.summary(cue: true, at: at(1)) == .init(ended: 1, pausedDays: 1))
precondition(restart.setPaused(false, id: restart.id, now: at(1)))
if restart.questionDay(at: at(1)) != nil {
    print("unexpected question after a whole day on pause")
    exit(1)
}
precondition(!restart.answer(.yes, id: restart.id, day: 0, now: at(1)))
precondition(restart.cueDay(at: at(1)) == 1)
precondition(restart.markShown(id: restart.id, day: 1, now: at(1)))
let restored = try JSONDecoder().decode(OnePractice.self, from: JSONEncoder().encode(restart))
precondition(restored == restart && restored.isValid && restored.questionDay(at: at(1, 1)) == nil)
precondition(restored.summary(cue: true, at: at(1)) == .init(ended: 1, pausedDays: 1))
precondition(restored.questionDay(at: at(2)) == 1)
// A pause within the reply window does not suppress an already eligible question.
precondition(restart.setPaused(true, id: restart.id, now: at(2)))
precondition(restart.summary(cue: true, at: at(2, 5)).pending == 1)
precondition(restart.setPaused(false, id: restart.id, now: at(2, 30)))
precondition(restart.questionDay(at: at(2, 30)) == 1)
precondition(restart.answer(.yes, id: restart.id, day: 1, now: at(2, 31)))
precondition(restart.isValid)

var draws = 0
var run = OnePractice(goal: .alcohol, now: start) {
    defer { draws += 1 }
    return draws != 2
}
let id = run.id
precondition(draws == 14 && run.isValid && !run.paused)
precondition(run.currentDay(at: at(0, -1)) == nil && run.currentDay(at: start) == 0)
precondition(run.interval(for: 13) == DateInterval(start: at(13), end: at(14)))
precondition(run.currentDay(at: at(1, -0.01)) == 0 && run.currentDay(at: at(1)) == 1)
precondition(run.questionDay(at: at(1, -0.01)) == nil)
precondition(!run.answer(.yes, id: id, day: 0, now: start))
precondition(!run.markShown(id: UUID(), day: 0, now: start))
precondition(run.markShown(id: id, day: 0, now: start))
let saved = try JSONEncoder().encode(run)
let loaded = try JSONDecoder().decode(OnePractice.self, from: saved)
precondition(loaded == run && loaded.isValid)
run = loaded
precondition(run.cueDay(at: at(0, 1)) == 0)
precondition(!run.markShown(id: id, day: 0, now: at(0, 1)))
precondition(run.summary(cue: true, at: at(0, 2)).ended == 0)
precondition(run.questionDay(at: at(1)) == 0 && run.cueDay(at: at(1)) == nil)
let firstOpen = OnePractice.Summary(ended: 1, shown: 1, pending: 1)
precondition(run.summary(cue: true, at: at(1)) == firstOpen)
precondition(run.summary(cue: true, at: at(2, -0.01)) == firstOpen)
precondition(run.summary(cue: true, at: at(2)) == .init(ended: 2, shown: 1, missing: 1, pending: 1))
precondition(run.summary(cue: false, at: at(3)) == .init(ended: 1, pending: 1))
precondition(run.summary(cue: false, at: at(4)) == .init(ended: 1, missing: 1))
precondition(!run.markShown(id: id, day: 1, now: at(1)))
precondition(!run.answer(.no, id: UUID(), day: 0, now: at(1)))
precondition(run.answer(.no, id: id, day: 0, now: at(1)))
precondition(!run.answer(.yes, id: id, day: 0, now: at(1, 2)))
precondition(run.cueDay(at: at(1, 3)) == 1) // Offered but never displayed.
precondition(run.answer(.skip, id: id, day: 1, now: at(2)))
precondition(run.cueDay(at: at(2)) == nil && !run.markShown(id: id, day: 2, now: at(2)))
precondition(run.answer(.yes, id: id, day: 2, now: at(3)))
precondition(!run.setPaused(true, id: UUID(), now: at(3)))
precondition(run.setPaused(true, id: id, now: at(3)))
precondition(run.cueDay(at: at(3)) == nil && run.questionDay(at: at(4)) == nil)
precondition(!run.answer(.yes, id: id, day: 3, now: at(4)))
precondition(run.setPaused(false, id: id, now: at(5)))
precondition(!run.answer(.yes, id: id, day: 3, now: at(5)))
precondition(run.questionDay(at: at(5)) == nil && run.cueDay(at: at(5)) == 5)
let cue = run.summary(cue: true, at: at(5))
precondition(cue.ended == 4 && cue.shown == 1 && cue.answered == 1 && cue.achieved == 1)
precondition(cue.skipped == 1 && cue.missing == 0 && cue.pausedDays == 2)
let control = run.summary(cue: false, at: at(5))
precondition(control.ended == 1 && control.shown == 0 && control.answered == 1 && control.achieved == 0)
var pausedEnd = run
precondition(pausedEnd.setPaused(true, id: id, now: at(14, -1)))
precondition(pausedEnd.setPaused(false, id: id, now: at(14, 1)))
precondition(pausedEnd.questionDay(at: at(14, 1)) == nil && pausedEnd.isValid)
precondition(run.setPaused(true, id: id, now: at(13)))
precondition(run.setPaused(false, id: id, now: at(14, -1)))
precondition(run.currentDay(at: at(14)) == nil)
precondition(run.questionDay(at: at(14)) == 13 && run.cueDay(at: at(14)) == nil)
let lastOpen = run.summary(cue: true, at: at(15, -0.01))
let lastClosed = run.summary(cue: true, at: at(15))
precondition(lastOpen.pending == 1 && lastClosed.pending == 0 && lastClosed.missing == lastOpen.missing + 1)
precondition(lastClosed.ended == lastClosed.missing + lastClosed.pausedDays + lastClosed.skipped + lastClosed.answered)
precondition(run.questionDay(at: at(15)) == nil)
precondition(!run.answer(.no, id: id, day: 13, now: at(15)))
precondition(run.answer(.no, id: id, day: 13, now: at(15, -0.01)))
precondition(run.isValid && draws == 14)

for goal in OnePractice.Goal.allCases {
    var other = OnePractice(goal: goal, now: start) { false }
    precondition(other.id != id && other.summary(cue: true, at: at(15)).ended == 0)
    precondition(other.answer(.yes, id: other.id, day: 0, now: at(1)))
    precondition(other.summary(cue: false, at: at(1)).achieved == (goal == .aware ? 1 : 0))
}

var json = try JSONSerialization.jsonObject(with: saved) as! [String: Any]
var days = json["days"] as! [[String: Any]]
func invalid(_ rows: [[String: Any]]) throws -> Bool {
    json["days"] = rows
    let data = try JSONSerialization.data(withJSONObject: json)
    return (try? JSONDecoder().decode(OnePractice.self, from: data))?.isValid != true
}
let version = json.removeValue(forKey: "protocolVersion")
let noVersion = try invalid(days)
json["protocolVersion"] = "local-one-practice-v2"
let wrongVersion = try invalid(days)
json["protocolVersion"] = version
let probability = days[13].removeValue(forKey: "probability")
let noProbability = try invalid(days)
days[13]["probability"] = 0.8
let wrongProbability = try invalid(days)
days[13]["probability"] = probability
precondition(version as? String == "local-one-practice-v1")
precondition(days.allSatisfy { $0["probability"] as? Double == 0.5 })
precondition(noVersion && wrongVersion && noProbability && wrongProbability)
let short = try invalid(Array(days.dropLast()))
days[0]["cue"] = false
let impossible = try invalid(days)
precondition(short && impossible)
print("ok")
'''


class OnePracticeTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("swiftc"), "requires Swift")
    def test_fourteen_windows(self):
        with tempfile.TemporaryDirectory() as tmp:
            main = Path(tmp) / "main.swift"
            main.write_text(HARNESS)
            exe = Path(tmp) / "one-practice"
            build = subprocess.run(["swiftc", str(SOURCE), str(main), "-o", str(exe)],
                                   capture_output=True, text=True)
            self.assertEqual(build.returncode, 0, build.stderr)
            for zone in ("America/Los_Angeles", "Asia/Tokyo"):
                with self.subTest(zone=zone):
                    result = subprocess.run([str(exe)], env={**os.environ, "TZ": zone},
                                            capture_output=True, text=True)
                    self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                    self.assertEqual(result.stdout.strip(), "ok")
