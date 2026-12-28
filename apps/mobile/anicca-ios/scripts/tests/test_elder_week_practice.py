"""Exercise the local practice counters with a synthetic history across DST."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

SOURCE = Path(__file__).resolve().parents[2] / "aniccaios/V13/Elder/ElderWeekPractice.swift"

MAIN = r'''
import Foundation
let calendar = Calendar(identifier: .gregorian)
func date(_ month: Int, _ day: Int, _ hour: Int = 8) -> Date {
    calendar.date(from: DateComponents(year: 2026, month: month, day: day, hour: hour))!
}
let key = "2026-03-07", shown = date(3, 7), tomorrow = date(3, 8)
var log = ElderWeekPractice()
func show(_ source: ElderWeekPractice.Source, _ time: Date = shown) {
    log.show(day: key, at: time, source: source, deeds: 1, complete: false)
}
func update(_ deeds: Int, _ complete: Bool, _ time: Date = shown + 100) {
    log.update(day: key, at: time, deeds: deeds, complete: complete)
}
func session(_ start: Date, _ seconds: Int, walking: Bool = false) {
    log.session(start: start, end: start + Double(seconds), seconds: seconds, walking: walking)
}

update(2, true)
session(shown + 1, 60)
show(.weekly, tomorrow)
precondition(log == ElderWeekPractice())
show(.weekly)
let original = log
update(2, true, shown - 1)
update(2, true, shown)
update(2, true, tomorrow)
session(shown - 1, 31)
session(shown, 30)
session(shown + 1, 29)
session(shown + 50, 29)
session(date(3, 8, 0) - 20, 40)
log.session(start: shown + 1, end: shown + 2, seconds: 30, walking: false)
precondition(log == original)

log.show(day: key, at: shown + 200, source: .weekly, deeds: 2, complete: true)
precondition(log == original)
update(2, true)
let pending = log.summary(at: shown + 300)[.weekly]!
precondition(pending.shown == 1 && pending.observing == 1 && pending.confirmed == 0 && pending.unknown == 0)
let valid = log.summary(at: tomorrow)[.weekly]!
precondition(valid.deed == 1 && valid.precepts == 1 && valid.confirmed == 1)
update(1, false, shown + 300)
let corrected = log.summary(at: tomorrow)[.weekly]!
precondition(corrected.unknown == 1 && corrected.confirmed == 0 && corrected.deed == 0 && corrected.precepts == 0)
session(shown + 301, 30)
session(shown + 340, 60, walking: true)
session(shown + 500, 60)
let stored = try JSONEncoder().encode(log)
log = try JSONDecoder().decode(ElderWeekPractice.self, from: stored)
let activity = log.summary(at: tomorrow)[.weekly]!
precondition(activity.sit == 1 && activity.walk == 1 && activity.session == 1 && activity.confirmed == 1)
show(.device, shown + 600)
show(.weekly, shown + 700)
let mixed = log.summary(at: tomorrow)
precondition(mixed.count == 1 && mixed[.mixed]?.shown == 1)

log = ElderWeekPractice()
for (i, source) in [ElderWeekPractice.Source.device, .daily, .manual, .fallback, .ineligible].enumerated() {
    let day = "2026-03-0\(i+1)"
    log.show(day: day, at: date(3, i+1), source: source, deeds: nil, complete: true)
    log.update(day: day, at: date(3, i+1) + 1, deeds: 1, complete: true)
    precondition(log.summary(at: tomorrow)[source]?.unknown == 1)
}
show(.device)
session(shown + 1, 30, walking: true)
let device = log.summary(at: tomorrow)[.device]!
precondition(device.shown == 2 && device.confirmed == 1 && device.unknown == 1 && device.walk == 1 && device.sit == 0)
precondition(log.summary(at: date(3, 29, 0))[.device]?.shown == 1)
log.trim(at: date(3, 29, 0))
precondition(log.summary(at: tomorrow)[.device]?.shown == 1)
log.trim(at: date(4, 4))
precondition(log == ElderWeekPractice())
let earliest = calendar.date(from: DateComponents(year: 1, month: 1, day: 1, hour: 8))!
log.show(day: "0001-01-01", at: earliest, source: .device, deeds: 0, complete: false)
precondition(log.summary(at: earliest)[.device]?.observing == 1)
'''


@unittest.skipUnless(shutil.which("swiftc"), "needs Swift")
class WeekPracticeTest(unittest.TestCase):
    def test_practice(self):
        with tempfile.TemporaryDirectory() as tmp:
            main = Path(tmp) / "main.swift"
            main.write_text(MAIN)
            exe = Path(tmp) / "practice"
            subprocess.run(["swiftc", SOURCE, main, "-o", exe], check=True)
            for zone in ("America/Los_Angeles", "Asia/Tokyo"):
                subprocess.run([exe], env=dict(os.environ, TZ=zone), check=True)
