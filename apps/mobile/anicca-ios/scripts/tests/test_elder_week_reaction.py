"""Real week selection / local storage, with isolated defaults and controllable foreground times."""
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

V13 = Path(__file__).resolve().parents[2] / "aniccaios/V13"

SWIFT = r'''
import Foundation
enum ChatClient {
    typealias Owner = String
    static var person = "first"
    static func currentOwner() -> String? { person }
}
class AppState {
    static let shared = AppState()
    var chatGeneration = UUID()
}
struct DailyWordPlan {
    static var current: DailyWordPlan?
    var own: [Int]?
}
enum ElderVoice {
    static var missing = ""
    static func url(_ key: String) -> URL? {
        key.hasPrefix(missing) && !missing.isEmpty ? nil : URL(fileURLWithPath: "/fixture")
    }
}
struct PracticeLog {
    struct Day {
        var minutes: Int?
        var deeds: Int?
        var precepts: [Int: Bool] = [:]
    }
    static func storageKey(for owner: String?) -> String? { owner }
    static var saved: [String: Day] = ["2026-12-28":Day(minutes: 5)]
    let days: [String: Day]
    init?(owner: ChatClient.Owner?, generation: UUID) { days = Self.saved }
}
final class TestDefaults {
    static let standard = TestDefaults()
    var values = [String: Data]()
    var reject = Set<String>()
    func object(forKey k: String) -> Any? { values[k] }
    func data(forKey k: String) -> Data? { values[k] }
    func set(_ value: Data, forKey k: String) { if !reject.contains(k) { values[k] = value } }
    func removeObject(forKey k: String) { if !reject.contains(k) { values[k] = nil } }
}
@MainActor enum ElderRecord {
    static let activeStarts: [Date] = []
    static var now = stamp("2026-12-29")
    static func dayKey(_ date: Date? = nil) -> String { format().string(from: date ?? now) }
}
func format() -> DateFormatter {
    let f = DateFormatter()
    f.locale = Locale(identifier: "en_US_POSIX")
    f.calendar = Calendar(identifier: .gregorian)
    f.dateFormat = "yyyy-MM-dd"
    return f
}
func stamp(_ day: String) -> Date { format().date(from: day)!.addingTimeInterval(3600) }
// STORE
@main enum Test {
    @MainActor static func main() throws {
        let d = "2026-12-29", next = "2026-12-30"
        let start = stamp(d), later = stamp(next)
        let actor = "first"
        L10n.lang = "ja"
        func load() -> ElderMemory { ElderMemory.load(for: actor) }
        func choice(_ manual: Bool = false) -> ElderSermonContext? {
            ElderRecord.sermonContext(manual: manual)
        }
        func report() throws -> [ElderWeekPractice.Source:ElderWeekPractice.Counts] {
            try JSONDecoder().decode(ElderWeekPractice.self, from: load().weekPractice!).summary(at: stamp("2026-12-31"))
        }
        precondition(ElderMemory.setDelegation(true, for: actor))
        var base = load()
        base.worry = "work"
        precondition(base.save(for: actor) && choice() == nil)
        precondition(ElderMemory.setDelegation(true, for: actor, weekly: true, day: d))
        precondition(load().weekConsent != nil && load().weekJoined == d)
        precondition(load().weekConsent != load().lotRevision)
        ElderVoice.missing = "precept."
        precondition(choice()!.source == .fallback)
        ElderVoice.missing = "sermon."
        precondition(choice()!.source == .fallback)
        ElderVoice.missing = ""
        let initial = choice()!
        precondition(initial.source == .device && initial.weeklyName == nil)
        ChatClient.person = "other"
        ElderRecord.showedSermon(initial, at: start)
        ChatClient.person = actor
        AppState.shared.chatGeneration = UUID()
        ElderRecord.showedSermon(initial, at: start)
        precondition(load().weekPractice == nil)
        let shown = choice()!
        ElderRecord.showedSermon(shown, at: start)
        ElderRecord.showedSermon(shown, at: start + 20)
        PracticeLog.saved[d] = .init(deeds: 1, precepts: [0:true,1:true,2:false,3:true,4:true])
        ElderRecord.recordedSermonPractice(on: d, at: start + 40)
        var counts = try report()
        precondition(counts[.device]?.deed == 1 && counts[.device]?.precepts == 1)
        PracticeLog.saved[d] = .init(deeds: 0)
        ElderRecord.recordedSermonPractice(on: d, at: start + 44)
        ElderRecord.recordedSermonPractice(on: d, at: start + 90, session: (start - 15, 105, false))
        counts = try report()
        precondition(counts[.device]?.unknown == 1)
        ElderRecord.recordedSermonPractice(on: d, at: start + 100, session: (start + 1, 40, true))
        counts = try report()
        precondition(counts[.device]?.walk == 1 && counts[.device]?.sit == 0)
        ElderRecord.now = later
        let empty = choice()!
        precondition(empty.source == .fallback)
        var week = load()
        week.weekStart = next
        week.weekLanguage = "ja"
        week.weekReply = try JSONSerialization.data(withJSONObject: ["start": next, "language": "ja",
            "sermons":Array(ElderPath.sermons.prefix(7))] as [String:Any])
        for other in [nil, d] as [String?] {
            week.weekStart = other
            precondition(week.save(for: actor))
            let wrongWeek = choice()!
            precondition(wrongWeek.source == .fallback && wrongWeek.weeklyName == nil, "mismatched week offered")
        }
        week.weekStart = next
        precondition(week.save(for: actor))
        let offer = choice()!
        precondition(offer.source == .weekly && offer.weeklyName == ElderPath.sermons[0])
        ElderVoice.missing = "precept."
        precondition(choice()!.source == .fallback && choice()!.weeklyName == nil)
        ElderVoice.missing = "sermon."
        precondition(choice()!.source == .fallback)
        ElderVoice.missing = ""
        DailyWordPlan.current = DailyWordPlan(own: [80])
        precondition(choice()!.source == .ineligible)
        ElderRecord.showedSermon(offer, at: later)
        DailyWordPlan.current = nil
        L10n.lang = "fr"
        ElderRecord.showedSermon(offer, at: later)
        L10n.lang = "ja"
        counts = try report()
        precondition(counts.count == 1)
        ElderRecord.showedSermon(offer, at: later)
        ElderRecord.recordedSermonPractice(on: d, at: later + 2)
        counts = try report()
        precondition(counts[.weekly]?.unknown == 1)
        ElderRecord.showedSermon(choice(true)!, at: later + 3)
        counts = try report()
        precondition(counts[.weekly] == nil && counts[.mixed]?.shown == 1)
        // Only the first displayed day leaves the window on the 29th local date.
        let savedTable = load().weekPractice
        ElderRecord.trimSermonPractice(at: stamp("2027-01-25"))
        precondition(load().weekPractice == savedTable)
        ChatClient.person = "second"
        ElderRecord.trimSermonPractice(at: stamp("2027-01-27"))
        ChatClient.person = actor
        precondition(load().weekPractice == savedTable)
        TestDefaults.standard.reject.insert(actor + ".elder")
        ElderRecord.trimSermonPractice(at: stamp("2027-01-26"))
        precondition(load().weekPractice == savedTable)
        TestDefaults.standard.reject.removeAll()
        ElderRecord.trimSermonPractice(at: stamp("2027-01-26"))
        counts = try report()
        precondition(counts.count == 1 && counts[.mixed]?.shown == 1)
        ElderRecord.trimSermonPractice(at: stamp("2027-01-27"))
        counts = try report()
        precondition(counts.isEmpty)
        let stale = load()
        precondition(ElderMemory.setDelegation(true, for: actor, weekly: false, day: next))
        precondition(load().lots == true && load().weekPractice == nil && load().weekReply == nil)
        precondition(!stale.save(for: actor))
        precondition(ElderMemory.setDelegation(true, for: actor, weekly: true, day: next))
        ElderRecord.showedSermon(offer, at: later)
        precondition(load().weekPractice == nil && load().weekConsent != stale.weekConsent)
        TestDefaults.standard.reject.insert(actor + ".elder")
        precondition(!ElderMemory.setDelegation(true, for: actor, weekly: false, day: next))
        precondition(load().lots == false && choice() == nil)
        TestDefaults.standard.reject.removeAll()
        precondition(ElderMemory.setDelegation(true, for: actor, weekly: false, day: next))
        precondition(load().weekConsent == nil)
        ElderMemory.erase(for: actor)
        precondition(load().lots == nil)
    }
}
'''


class SermonReaction(unittest.TestCase):
    def test_returning_to_the_room_prunes_even_when_the_menu_is_open(self):
        room = (V13 / "Elder/ElderRoomView.swift").read_text()
        arrive = room.split("private func arrive(_ phase: ScenePhase) {", 1)[1]
        self.assertIn("ElderRecord.trimSermonPractice()", arrive.split("record.reload()", 1)[0])

    def test_only_committed_activity_enters_the_comparison(self):
        source = (V13 / "Elder/ElderRecord.swift").read_text()
        self.assertTrue("recordedSermonPractice(on: key)" in source)
        self.assertTrue("recordedSermonPractice(on: dayKey(start)" in source)
        for path, label in [("MainTabsView.swift", "selected"), ("ChatView.swift", "today")]:
            self.assertIn("recordedSermonPractice(on: " + label + ")",
                          [s.strip().replace("ElderRecord.", "") for s in (V13 / path).read_text().splitlines()])

    @unittest.skipUnless(shutil.which("swiftc"), "requires Swift")
    def test_week_choice_and_real_storage(self):
        source = (V13 / "Elder/ElderRecord.swift").read_text()
        store = source[source.index("extension ElderMemory {"):].replace("UserDefaults", "TestDefaults")
        files = ["Elder/ElderPath.swift", "Elder/ElderRelief.swift", "Elder/ElderWeek.swift",
                 "Elder/ElderWeekPractice.swift", "Elder/ElderSermonContext.swift", "OnboardingConfig.swift"]
        with tempfile.TemporaryDirectory() as tmp:
            program, exe = Path(tmp) / "trial.swift", Path(tmp) / "trial"
            shutil.copyfile(V13 / "Elder/elder-script.json", Path(tmp) / "elder-script.json")
            program.write_text(SWIFT.replace("// STORE", store))
            built = subprocess.run(["swiftc", "-parse-as-library", *[V13 / x for x in files], program, "-o", exe],
                                   capture_output=True, text=True)
            self.assertEqual(built.returncode, 0, built.stderr[-1700:])
            result = subprocess.run([exe], capture_output=True, text=True, timeout=20)
            self.assertEqual(result.returncode, 0, result.stderr[:650])
