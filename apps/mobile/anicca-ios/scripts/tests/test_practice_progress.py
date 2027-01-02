"""Exercise the real pure Swift derivation with synthetic, local civil-date fixtures."""
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parents[2]
SOURCE = APP / "aniccaios/V13/PracticeProgress.swift"

HARNESS = r'''
import Foundation
func check(_ condition: @autoclosure () -> Bool, _ message: String) {
    if !condition() { fatalError(message) }
}
func e(_ minutes: Int? = nil, _ deeds: Int? = nil, _ precepts: [Int:Bool] = [:]) -> PracticeProgress.Entry {
    .init(precepts: precepts, deeds: deeds, minutes: minutes)
}

// Empty, reported zero, and unknown are different.
let empty = PracticeProgress(entries: [:], today: "2026-12-24")
check(empty.totalMinutes == nil && empty.totalKindActs == nil, "empty totals stay nil")
check(empty.meditationDays == 0 && empty.practiceDays == 0 && empty.reflectionDays == 0 && empty.currentStreak == 0, "empty counts")
check(empty.recentDays.count == 7 && empty.recentDays.last?.key == "2026-12-24", "calendar")
check(empty.recentDays.allSatisfy { $0.minutes == nil }, "unknown calendar days")
let explicitZero = PracticeProgress(entries: ["2026-12-24":e(0,0,[0:false])], today:"2026-12-24")
check(explicitZero.totalMinutes == 0 && explicitZero.totalKindActs == 0, "explicit zero")
check(explicitZero.reflectionDays == 1 && explicitZero.meditationDays == 0 && explicitZero.practiceDays == 1, "reflection not moral scoring")
check(explicitZero.recentDays.last?.minutes == 0, "explicit zero calendar")

// Same-key changes replace a daily total, not add another session.
var entries = ["2026-12-21":e(10,2,[0:false]),"2026-12-22":e(20,3,[1:true]),"2026-12-23":e(30,nil,[2:false]),"2026-12-24":e(nil,4,[3:false])]
let prior = PracticeProgress(entries: entries, today: "2026-12-24")
check(prior.totalMinutes == 60 && prior.totalKindActs == 9 && prior.reflectionDays == 4 && prior.practiceDays == 4, "separate objectives")
check(prior.currentStreak == 3 && prior.meditationDays == 3, "today can still be practiced")
entries["2026-12-24"] = e(0,4,[3:false])
check(PracticeProgress(entries:entries,today:"2026-12-24").currentStreak == 3, "zero today is not shame")
entries["2026-12-24"] = e(15,4,[3:false])
entries["2026-12-24"] = e(25,4,[3:false])
let edited = PracticeProgress(entries:entries,today:"2026-12-24")
check(edited.totalMinutes == 85 && edited.meditationDays == 4 && edited.currentStreak == 4, "edit replaces")
entries.removeValue(forKey:"2026-12-23")
let deleted = PracticeProgress(entries:entries,today:"2026-12-24")
check(deleted.totalMinutes == 55 && deleted.currentStreak == 1 && deleted.longestStreak == 2, "deletion updates all")

// Gregorian civil-day adjacency, independent of device time zone and DST.
let leap = PracticeProgress(entries:["2024-02-28":e(2),"2024-02-29":e(1),"2024-03-01":e(1)], today:"2024-03-01")
check(leap.currentStreak == 3, "leap day")
let dst = PracticeProgress(entries:["2026-03-07":e(1),"2026-03-08":e(1),"2026-03-09":e(1)],today:"2026-03-09")
check(dst.currentStreak == 3, "DST")
let year = PracticeProgress(entries:["2025-12-31":e(1),"2026-01-01":e(1)],today:"2026-01-02")
check(year.currentStreak == 2, "cross year")
check(PracticeProgress(entries:["2025-12-31":e(1)],today:"2026-01-02").currentStreak == 0, "gap resets")
let invalid = PracticeProgress(entries:["2026-12-25":e(99,99,[1:true]),"2026-02-30":e(20,20,[2:false]),"2026-12-23":e(-1,-1,[6:true]),"2026-12-22":e(1441,0,[0:false])],today:"2026-12-24")
check(invalid.totalMinutes == nil && invalid.totalKindActs == 0 && invalid.reflectionDays == 1, "invalid/out of range ignored")
check(invalid.currentStreak == 0, "invalid minutes never practice")
check(PracticeProgress(entries:["2026-12-24":e(10)],today:"not a date").recentDays.isEmpty, "invalid today fails closed")
let overflow = PracticeProgress(entries:["2026-12-23":e(nil,Int.max),"2026-12-24":e(nil,1)],today:"2026-12-24")
check(overflow.totalKindActs == nil, "unknown overflow not inflated")
// Each practice keeps its own run. A precept day needs all five kept, one difficult answer is not enough.
let kept = Dictionary(uniqueKeysWithValues: (0..<5).map { ($0, true) })
var hard = kept; hard[3] = false
func full(_ precepts: [Int:Bool], _ aware: Int?) -> PracticeProgress.Entry { .init(precepts: precepts, deeds: 1, minutes: nil, aware: aware) }
let runs = PracticeProgress(entries: ["2026-12-21":full(kept,1),"2026-12-22":full(hard,0),"2026-12-23":full(kept,2),"2026-12-24":full([0:true],nil)], today:"2026-12-24").streaks
check(runs[.precepts]!.current == 1 && runs[.precepts]!.longest == 1 && !runs[.precepts]!.doneToday, "kept days")
check(runs[.precepts]!.week == [false,false,false,true,false,true,false], "week dots")
check(runs[.deeds]!.current == 4 && runs[.deeds]!.doneToday, "kind acts run")
check(runs[.aware]!.current == 1 && runs[.meditation]!.current == 0, "separate runs")
// A gap of up to three days is joined by three kinds of practice on one day. Missed days are never counted.
func some(_ kinds: Int) -> PracticeProgress.Entry { .init(precepts: kinds > 3 ? [0:false] : [:], deeds: kinds > 1 ? 1 : 0, minutes: kinds > 2 ? 5 : nil, aware: 1) }
func milestone(_ earlier: [Int], _ today: Int, from: Int = 0, to: Int = 1) -> String? {
    func progress(_ kinds: Int) -> PracticeProgress {
        let key = String(format: "2026-12-%02d", today)
        var days = Dictionary(uniqueKeysWithValues: earlier.map { (String(format: "2026-12-%02d", $0), some(1)) })
        if kinds > 0 { days[key] = some(kinds) }
        return PracticeProgress(entries: days, today: key)
    }
    return progress(to).milestone(since: progress(from), onLatestDay: !earlier.contains { $0 > today })?.rawValue
}
check(milestone([], 1) == "first_drop", "first saved practice")
check(milestone([], 1, to: 0) == nil && milestone([], 1, from: 1, to: 2) == nil, "unchanged or more practice today")
check(milestone(Array(1...5), 6) == nil, "six days")
check(milestone(Array(1...6), 7) == "first_seven", "seventh day")
check(milestone(Array(1...6), 7, from: 1, to: 2) == nil, "seventh day counted once")
check(milestone(Array(1...7) + Array(15...20), 21) == nil, "a second run of seven")
check(milestone(Array(1...6), 10, from: 2, to: 3) == "first_seven", "mending on the third practice kind")
check(milestone([2], 1) == nil, "moving back a day does not repeat the first drop")
check(milestone(Array(1...6) + [8], 7) == nil, "moving back after a joined seventh day does not repeat it")
let run = ["2026-12-18":some(1),"2026-12-19":some(1),"2026-12-20":some(1)]
func after(_ more: [String: PracticeProgress.Entry], _ today: String) -> PracticeProgress {
    PracticeProgress(entries: run.merging(more) { $1 }, today: today)
}
check(after([:],"2026-12-21").mend == nil, "nothing to join while the row still stands")
// Rest passes come first: two to start with, one spent by itself for each missed day. Joining is only for what they cannot cover.
let oneOff = after([:],"2026-12-22"), twoOff = after([:],"2026-12-23")
check(oneOff.mend == nil && oneOff.practice.current == 3 && oneOff.practice.passes == 1 && oneOff.practice.rested == 1, "a pass covers one day")
check(twoOff.mend == nil && twoOff.practice.current == 3 && twoOff.practice.passes == 0 && twoOff.practice.rested == 2, "two passes cover two days")
check(oneOff.practiceDays == 3 && oneOff.practice.week == [false,false,true,true,true,false,false], "a covered day is not a day of practice")
let backNext = after(["2026-12-22":some(1)],"2026-12-22").practice
check(backNext.current == 4 && backNext.passes == 1 && backNext.rested == 1 && backNext.longest == 4, "one practice carries the row on after a covered day")
check(after(["2026-12-22":some(1)],"2026-12-23").practice.rested == 0, "yesterday was practised")
check(after([:],"2026-12-24").practice.current == 0 && after([:],"2026-12-24").practice.passes == 0, "three days off break the row")
check(after([:],"2026-12-21").practice.stands == 2 && oneOff.practice.stands == 1 && twoOff.practice.stands == 0, "how long the row stands without the app")
check(after([:],"2026-12-20").practice.stands == 3 && after([:],"2026-12-24").practice.stands == 0, "today's practice holds tomorrow too")
check(after([:],"2026-12-24").mend == .init(days: 3, done: 0), "three days missed can be joined")
check(after([:],"2026-12-25").mend == nil, "four days missed starts anew")
let two = after(["2026-12-24":some(2)],"2026-12-24")
check(two.mend == .init(days: 3, done: 2) && two.practice.current == 1, "two kinds are not yet enough")
let joined = after(["2026-12-24":some(3)],"2026-12-24")
check(joined.practice.current == 4 && joined.practice.longest == 4 && joined.mend == nil, "three kinds join the row")
check(joined.joined && !after(["2026-12-24":some(2)],"2026-12-24").joined && !after(["2026-12-23":some(3)],"2026-12-23").joined, "only a gap the passes could not cover is a joining")
check(joined.practiceDays == 4 && joined.practice.week == [true,true,true,false,false,false,true], "missed days stay missed")
check(joined.streaks[.aware]!.current == 1, "each kind keeps its own run")
check(after(["2026-12-24":some(4)],"2026-12-25").practice.current == 4, "the joined row still stands the next day")
check(after(["2026-12-24":some(3)],"2026-12-26").practice.current == 4, "a joined row has passes too")
check(after(["2026-12-24":some(3)],"2026-12-28").mend == .init(days: 4, done: 0), "a joined row can be joined again")
check(after(["2026-12-24":some(1),"2026-12-25":some(3)],"2026-12-25").practice.current == 2, "only the day of return joins")
check(after(["2026-12-23":some(1),"2026-12-24":some(3)],"2026-12-24").practice.current == 5, "two days off are covered without joining")
check(PracticeProgress(entries: ["2026-12-20":some(1)], today:"2026-12-24").mend == nil, "one day is not a row to join")
// "A second drop tomorrow" is only true on the day of the very first practice.
let begun = ["2026-12-20":some(1)]
check(PracticeProgress(entries: begun, today:"2026-12-20").firstDropToday, "the first day")
check(!PracticeProgress(entries: begun, today:"2026-12-21").firstDropToday && !PracticeProgress(entries: begun, today:"2026-12-22").firstDropToday, "not after resting")
check(!PracticeProgress(entries: begun.merging(["2026-12-22":some(1)]) { a, _ in a }, today:"2026-12-22").firstDropToday, "nor on the second practice")
check(PracticeProgress(entries: ["2026-12-20":some(1)], today:"2026-12-22").practice.current == 1, "the first drop is covered too")
// Offsets from a fixed day; the row is long enough to see passes come back.
func civil(_ n: Int) -> String {
    var c = Calendar(identifier: .gregorian); c.timeZone = TimeZone(secondsFromGMT: 0)!
    let f = DateFormatter(); f.calendar = c; f.timeZone = c.timeZone; f.locale = Locale(identifier: "en_US_POSIX"); f.dateFormat = "yyyy-MM-dd"
    return f.string(from: c.date(byAdding: .day, value: n, to: f.date(from: "2026-01-01")!)!)
}
func walk(_ days: [Int], _ today: Int, kinds: Int = 1) -> PracticeProgress {
    PracticeProgress(entries: Dictionary(uniqueKeysWithValues: days.map { (civil($0), some(kinds)) }), today: civil(today))
}
check(walk(Array(0...20), 20).practice.passes == 2, "never more than two")
check(walk([0, 1, 4, 5, 6, 7], 7).practice.passes == 0, "spent, and only six days so far")
check(walk([0, 1, 4, 5, 6, 7, 8], 8).practice.passes == 1, "the seventh day brings one back")
let spent = walk([0, 1, 4], 6)
check(spent.practice.current == 0 && spent.mend == .init(days: 3, done: 0), "with no pass left, one day off can be joined")
check(walk([0, 1, 4, 6], 6).practice.passes == 2, "a new walk starts with two")
// Nobody loses a day when this rule arrives: no row is ever shorter than the old rule made it, and the total is untouched.
func before(_ days: [Int], _ today: Int, _ kinds: Int) -> Int {
    var run = 0, last: Int?
    for d in days { let gap = last.map { d - $0 } ?? 99; run = gap == 1 || (gap <= 4 && run > 1 && kinds >= 3) ? run + 1 : 1; last = d }
    return last.map { today - $0 <= 1 } == true ? run : 0
}
for mask in 0..<4096 {
    let days = (0..<12).filter { mask >> $0 & 1 == 1 }
    for kinds in [1, 3] {
        let now = walk(days, 11, kinds: kinds)
        check(now.practice.current >= before(days, 11, kinds), "a row got shorter")
        check(now.practiceDays == days.count && now.practice.current <= days.count && (0...2).contains(now.practice.passes), "a covered day was counted")
        check(now.practice.current == 0 || now.mend == nil || now.practice.doneToday, "joining offered while the row stands")
    }
}
print("practice-progress actual Swift checks passed")
'''

class PracticeProgressContract(unittest.TestCase):
    def test_saved_seven_survives_backdating(self):
        if shutil.which("swiftc") is None:
            self.skipTest("Native Swift compiler unavailable")
        v13 = SOURCE.parent
        record = (v13 / "Elder/ElderRecord.swift").read_text()
        log = (v13 / "MainTabsView.swift").read_text()
        today = (v13 / "PracticeToday.swift").read_text()
        # Use the actual log and save path with an isolated defaults suite and a local event sink.
        harness = r'''
import Foundation
let suite = "practice-test-" + UUID().uuidString
let storage = UserDefaults(suiteName: suite)!
defer { storage.removePersistentDomain(forName: suite) }
enum ChatClient {
    enum Owner { case guest(String), member(String) }
    static var owner = Owner.guest("one")
    static func currentOwner() -> Owner? { owner }
}
enum DecisionRecordBuilder { static func sha256Hex(_ s: String) -> String { s } }
struct AppState { static let shared = AppState(); let chatGeneration = UUID() }
struct ElderMemory: Codable { var lots: Bool? }
enum PracticeSync { static func queue(_ days: [String: PracticeLog.Day]) {} }
enum V13Analytics {
    static var sevens = 0
    static func milestone(_ m: PracticeProgress.Milestone) { if m == .firstSeven { sevens += 1 } }
}
''' + log[log.index("struct PracticeLog {"):].split("\n}", 1)[0] + "\n}\n" + today.split("import SwiftUI")[1].split("\n}", 1)[0] + r'''
}
enum ElderRecord {
    static var date = ""
    static func dayKey() -> String { date }
''' + record[record.index("    private static func log()"):record.index("    var day:")] + record[
            record.index("    static func practice("):record.index("        showOutside(log.days)", record.index("    static func practice("))
        ] + "        return true\n    }\n}\n" + record[record.index("extension ElderMemory {"):] + r'''
func save(_ day: Int) {
    ElderRecord.date = String(format: "2026-12-%02d", day)
    ElderRecord.practice {
        $0.aware = 1
        if day == 10 { $0.deeds = 1; $0.minutes = 5 }
    }
}
(1...6).forEach(save)
save(10)
precondition(V13Analytics.sevens == 1, "first mend")
save(9)
(11...15).forEach(save)
precondition(V13Analytics.sevens == 1, "backdated practice counted seven twice")
ChatClient.owner = .member("one")
(1...7).forEach(save)
precondition(V13Analytics.sevens == 2, "independent owner")
ChatClient.owner = .guest("one")
PracticeLog.erase(for: ChatClient.owner)
(1...7).forEach(save)
precondition(V13Analytics.sevens == 3, "erasing history resets milestone")
// Existing history predating measurement has no separate achievement flag.
ChatClient.owner = .guest("existing")
let generation = AppState.shared.chatGeneration
var existing = PracticeLog(owner: ChatClient.owner, generation: generation)!
for day in 1...6 { existing.save(.init(aware: 1), for: "2026-12-0\(day)", current: generation) }
existing.save(.init(deeds: 1, minutes: 5, aware: 1), for: "2026-12-10", current: generation)
save(9)
(11...15).forEach(save)
precondition(V13Analytics.sevens == 3, "existing achievement is not sent retroactively")
'''
        with tempfile.TemporaryDirectory() as temp:
            main = Path(temp) / "main.swift"
            main.write_text(harness.replace("UserDefaults.standard", "storage").replace("UserDefaults = .standard", "UserDefaults = storage"))
            exe = Path(temp) / "backdating"
            compiled = subprocess.run(["swiftc", str(SOURCE), str(main), "-o", str(exe)], capture_output=True, text=True)
            self.assertEqual(compiled.returncode, 0, compiled.stderr)
            result = subprocess.run([str(exe)], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)

    def test_real_swift_derivation(self):
        self.assertTrue(SOURCE.is_file(), "Missing pure PracticeProgress implementation")
        if shutil.which("swiftc") is None:
            self.skipTest("Native Swift compiler unavailable")
        with tempfile.TemporaryDirectory() as temp:
            work = Path(temp)
            main = work / "main.swift"
            main.write_text(HARNESS)
            exe = work / "practice-progress"
            compiled = subprocess.run(["swiftc", str(SOURCE), str(main), "-o", str(exe)], capture_output=True, text=True)
            self.assertEqual(compiled.returncode, 0, compiled.stderr)
            for zone in ("Pacific/Kiritimati", "America/Los_Angeles", "Asia/Tokyo"):
                import os
                result = subprocess.run([str(exe)], capture_output=True, text=True, env={**os.environ, "TZ": zone})
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("practice-progress actual Swift checks passed", result.stdout)

    def test_reflection_is_wired_without_new_storage_or_moral_score(self):
        source = (APP / "aniccaios/V13/MainTabsView.swift").read_text()
        self.assertIn("meditationHistory", source)
        self.assertIn("PracticeStreakBoard(streaks: meditationHistory.streaks)", source)
        self.assertIn("v13-practice-progress", source)
        self.assertIn("v13-practice-recent", source)
        self.assertIn("NSSystemTimeZoneDidChange", source)
        progress = SOURCE.read_text()
        for forbidden in ("UserDefaults", "URLSession", "UIApplication", "ActivityKit", "WidgetKit"):
            self.assertNotIn(forbidden, progress)
