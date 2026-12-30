"""The widget reads the same row as the water jar, and shows a face for the hour."""
import json
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parents[2]

HARNESS = r'''
import Foundation
enum AppGroup { static let userDefaults = UserDefaults.standard }
func check(_ ok: Bool, _ message: String) { if !ok { print("FAIL " + message); exit(1) } }
let suite = "elder-widget-test-" + UUID().uuidString
let store = UserDefaults(suiteName: suite)!
let parse = DateFormatter()
parse.calendar = Calendar(identifier: .gregorian); parse.locale = Locale(identifier: "en_US_POSIX"); parse.dateFormat = "yyyy-MM-dd HH"
func at(_ day: Int, _ hour: Int = 12) -> Date { parse.date(from: String(format: "2026-12-%02d %02d", day, hour))! }
func progress(_ days: [Int], _ today: Int) -> PracticeProgress {
    PracticeProgress(entries: Dictionary(uniqueKeysWithValues: days.map {
        (String(format: "2026-12-%02d", $0), PracticeProgress.Entry(precepts: [:], deeds: nil, minutes: 1)) }),
        today: String(format: "2026-12-%02d", today))
}
check(ElderCounts.load(on: at(1), from: store).row == nil, "nothing saved yet")
// Whatever was saved, and however long the app stays closed, the widget says what the jar would say.
for days in [[1], [1, 2, 3], [1, 2, 4], [1, 2, 5], [1, 2, 3, 4, 5, 6, 7, 8], [1, 2, 5, 6], [1, 9]] {
    for saved in days.last!...(days.last! + 4) {
        let p = progress(days, saved)
        ElderWidgetStore.save(day: String(format: "2026-12-%02d", saved), aware: 2, deeds: 1, days: p.practiceDays, practice: p.practice, in: store)
        for later in saved...(saved + 5) {
            let seen = ElderCounts.load(on: at(later), from: store), jar = progress(days, later)
            check(seen.row == jar.practice.current, "row \(days) saved \(saved) seen \(later)")
            check(seen.days == jar.practiceDays && seen.done == jar.practice.doneToday, "days \(days) \(saved) \(later)")
            check(seen.aware == (later == saved ? 2 : 0), "today's counts start again")
        }
    }
}
// Saved by the version before: no row yet, so none is made up.
store.set(["day": "2026-12-10", "aware": 1, "deeds": 0, "days": 5], forKey: "elder.widget")
let old = ElderCounts.load(on: at(10), from: store)
check(old.row == nil && old.days == 5 && old.aware == 1, "an older record still opens")
UserDefaults().removePersistentDomain(forName: suite)

check(ElderLook(hour: 7, done: false) == .morning && ElderLook(hour: 15, done: false) == .day, "morning and day")
check(ElderLook(hour: 21, done: false) == .night && ElderLook(hour: 2, done: false) == .night, "night")
check((0..<24).allSatisfy { ElderLook(hour: $0, done: true) == .done }, "after practice")
check(Set(ElderLook.allCases.map(\.face)).count == 4, "four faces")
check([7, 15, 21, 2].map(ElderLook.room) == ["elder-room-morning", "elder-room-outdoors", "elder-room-night", "elder-room-night"], "the room keeps to the hour")
let turns = ElderLook.turns(after: at(10, 12), calendar: .current)
check(turns == [at(10, 18), at(11, 0), at(11, 4), at(11, 10)], "a new entry whenever the face or the day turns")
print("ok")
'''


class ElderWidget(unittest.TestCase):
    @unittest.skipUnless(shutil.which("swiftc"), "needs a Swift compiler")
    def test_the_widget_and_the_jar_say_the_same(self):
        with tempfile.TemporaryDirectory() as tmp:
            main, exe = Path(tmp) / "main.swift", Path(tmp) / "widget"
            main.write_text(HARNESS)
            files = ["AniccaWidget/ElderCounts.swift", "aniccaios/V13/PracticeProgress.swift", "aniccaios/Shared/ElderWidgetStore.swift"]
            build = subprocess.run(["swiftc", *(str(APP / f) for f in files), str(main), "-o", str(exe)], capture_output=True, text=True)
            self.assertEqual(build.returncode, 0, build.stderr[-3000:])
            run = subprocess.run([str(exe)], capture_output=True, text=True, timeout=60)
            self.assertEqual(run.stdout.strip(), "ok", run.stderr[-500:])

    def test_the_hours_are_those_of_the_room(self):
        room = (APP / "aniccaios/V13/Elder/ElderArt.swift").read_text()
        widget = (APP / "AniccaWidget/ElderCounts.swift").read_text()
        ranges = re.findall(r"case (\d+\.\.<\d+):", room.split("enum ElderScene", 1)[1].split("default", 1)[0])
        self.assertEqual(ranges, re.findall(r"case (\d+\.\.<\d+):", widget))

    def test_every_face_is_a_small_copy_of_a_picture_in_the_app(self):
        """A widget has little memory, so the faces are the app's own, made small."""
        source = (APP / "AniccaWidget/ElderCounts.swift").read_text()
        faces = re.findall(r'return "(v13-[a-z]+)"', source)
        self.assertEqual(len(set(faces)), 4)
        catalog = APP / "AniccaWidget/Assets.xcassets"
        self.assertEqual({p.stem for p in catalog.glob("v13-*.imageset")}, set(faces))
        for face in faces:
            self.assertTrue((APP / f"aniccaios/V13/Assets.xcassets/{face}.imageset").is_dir())
            folder = catalog / f"{face}.imageset"
            name = json.loads((folder / "Contents.json").read_text())["images"][0]["filename"]
            self.assertLess((folder / name).stat().st_size, 60_000)

    def test_every_room_is_a_small_copy_of_a_picture_in_the_app(self):
        source = (APP / "AniccaWidget/ElderCounts.swift").read_text()
        rooms = re.findall(r'return "(elder-room-[a-z]+)"', source)
        self.assertEqual(sorted(rooms), ["elder-room-morning", "elder-room-night", "elder-room-outdoors"])
        for room in rooms:
            self.assertTrue((APP / f"aniccaios/V13/Assets.xcassets/{room}.imageset").is_dir())
            folder = APP / f"AniccaWidget/Assets.xcassets/{room}.imageset"
            name = json.loads((folder / "Contents.json").read_text())["images"][0]["filename"]
            self.assertLess((folder / name).stat().st_size, 60_000)


if __name__ == "__main__":
    unittest.main()
