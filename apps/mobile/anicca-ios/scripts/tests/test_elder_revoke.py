"""Use real memory and isolated stores. No notifications, accounts or network."""
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

V13 = Path(__file__).resolve().parents[2] / "aniccaios/V13"

TEST = r'''
import Foundation
enum ChatClient {
    typealias Owner = String
    static func currentOwner() -> String? { "a" }
}
enum ElderRecord {
    static let activeStarts: [Date] = []
    static func dayKey() -> String { "2026-12-29" }
    // REMEMBER
}
enum ReminderPlanner {
    static func replanBells(for person: String) { preconditionFailure("unexpected replan") }
}
enum V13Analytics {
    static var reports = 0, last = 0, drawn = 0
    static func lastCall(_ value: ElderMemory.Rung) { last += 1 }
    static func lastCallDrawn(_ value: ElderMemory.Rung) { drawn += 1 }
    static func bell(_ value: ElderMemory.Rung) { reports += 1 }
}
enum PracticeLog {
    // STOP_MEMORY
    static func storageKey(for owner: String?) -> String? { owner }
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
// STORE
let db = TestDefaults.standard
func choose(_ allow: Bool, _ person: String?) -> Bool {
    ElderMemory.setDelegation(allow, for: person)
}
func load(_ person: String) -> ElderMemory { ElderMemory.load(for: person) }
let a = "a", b = "b", key = a + ".elder", stopped = key + ".withdrawn"
let day = "2026-12-29"
func checkStopped(_ id: UUID?) {
    var current = load(a)
    precondition(current.lots != true && current.lotRevision != id)
    precondition(current.lastCalls == nil)
    precondition(current.plan == nil && current.draw(on: day) == nil)
    precondition(!current.asksPlan(on: day) && load(b).lots == true)
}

func collect() {
    let now = Date(), person = ChatClient.currentOwner()
    var memory = load(a)
    // COLLECT
}

func drawLast() {
    var memory = load(a)
    let calendar = Calendar.current
    let draw = memory.lastCallDraw(on: day, hard: false)
    let lastDrawn: (day: String, fire: Date, draw: ElderMemory.LastDraw, new: Bool)? = (day, Date(), draw.draw, draw.new)
    // DRAW
}

let file = URL(fileURLWithPath: "pause.json")
if CommandLine.arguments.count > 1 {
    db.values = try JSONDecoder().decode([String: Data].self, from: Data(contentsOf: file))
    let stale = try JSONDecoder().decode(ElderMemory.self, from: db.values[key]!)
    precondition(stale.lots == true)
    checkStopped(stale.lotRevision)
    precondition(choose(true, a))
    precondition(load(a).lots == true && load(a).lotRevision != stale.lotRevision)
    precondition(load(a).plan == nil)
    print("restart ok")
    exit(0)
}
precondition(!choose(false, nil) && !choose(true, nil))
precondition(choose(true, b))
for failure in [Set([key]), Set([key, stopped]), Set<String>()] {
    precondition(choose(true, a))
    var stale = load(a)
    let original = stale.lotRevision
    precondition(original != nil && choose(true, a) && load(a).lotRevision == original)
    stale.plan = .init(teaching: "t", source: "s", bells: [], sermon: [],
                       sit: .init(kind: "sit", minutes: 3), model: "test")
    _ = stale.draw(on: day)
    let night = stale.lastCallDraw(on: day, hard: false).draw
    stale.lastCalls = [.init(at: Date(), kind: "last", text: night.line, minute: 1320, why: "last")]
    precondition(stale.save(for: a))
    db.reject = failure
    precondition(choose(false, a) == failure.isEmpty)
    checkStopped(original)
    if failure == [key] { try JSONEncoder().encode(db.values).write(to: file) }
    db.reject = []
    precondition(!stale.save(for: a))
    checkStopped(original)
    var practice = load(a)
    practice.firstDay = day
    precondition(practice.save(for: a))
    precondition(load(a).firstDay == day)
    checkStopped(original)
    db.reject = [key]
    precondition(!choose(true, a))
    checkStopped(original)
    db.reject = []
    precondition(choose(true, a))
    let new = load(a)
    precondition(new.lots == true && new.lotRevision != original)
    precondition(new.lastCalls == nil && new.lastDraws?[day]?.id != night.id)
    precondition(new.plan == nil && new.draws?[day]?.assignments == nil)
    precondition(!stale.save(for: a))
    precondition(load(a).lotRevision == new.lotRevision)
}
let allowed = load(a)
let raw = db.values[key]!, saved = allowed.lotRevision
db.values[key] = Data([0xff])
precondition(!choose(false, a) && db.values[key] == Data([0xff]))
db.values[key] = raw
checkStopped(saved)
db.reject = [stopped]
precondition(!choose(true, a))
checkStopped(saved)
db.reject = []
precondition(choose(false, a))
checkStopped(saved)
// Count each confirmed draw and result once, even if the scheduler retries after a failed write.
precondition(choose(true, a))
db.reject = [key]
drawLast()
drawLast()
precondition(V13Analytics.drawn == 0)
db.reject = []
drawLast()
drawLast()
precondition(V13Analytics.drawn == 1)
var usual = load(a)
usual.rung = (0..<6).map { i in
    .init(at: Date().addingTimeInterval(-7400 - Double(i)), kind: "usual", text: "bell", minute: i, why: "usual")
}
usual.lastCalls = [.init(at: Date().addingTimeInterval(-7400), kind: "last", text: "call.teeth", minute: 1320,
                           why: "last", lot: .init(id: "night", sent: true, chance: 1))]
precondition(usual.save(for: a))
db.reject = [key]
collect()
collect()
let beforeRecovery = V13Analytics.reports + V13Analytics.last
db.reject = []
collect()
collect()
ElderMemory.erase(for: a)
let restored = allowed.save(for: a)
precondition(!restored && beforeRecovery == 0 && V13Analytics.reports == 6 && V13Analytics.last == 1,
             "unexpected results before recovery: \(beforeRecovery), total: \(V13Analytics.reports), stale write: \(restored)")
precondition(load(a).lots == nil && load(b).lots == true)
precondition(!db.values.keys.contains(where: { $0.hasPrefix(key) }))
print("ok")
'''


class ElderRevoke(unittest.TestCase):
    @unittest.skipUnless(shutil.which("swiftc"), "Swift compiler unavailable")
    def test_persistence_failure_never_restores_the_previous_permission(self):
        record = (V13 / "Elder/ElderRecord.swift").read_text()
        storage = record[record.index("extension ElderMemory {"):].replace("UserDefaults", "TestDefaults")
        tabs = (V13 / "MainTabsView.swift").read_text()
        stops = tabs[tabs.index("    final class StopMemory:"):tabs.index("    static let unsavedStops")]
        planner = (V13 / "OnboardingState.swift").read_text()
        start = planner.index("            let results = memory.takeRung(now: now")
        collect = planner[start:planner.index("            let words = DailyWordPlan.effective(", start)]
        draw = planner[planner.index("            let lastRung:"):planner.index("            let last: (Date, UNNotificationRequest)?")]
        remember = record[record.index("    static func remember("):record.index("    func practice(on key:")]
        crisis = (V13 / "CrisisSupport.swift").read_text()
        support = crisis[crisis.index("enum MedicineSupport"):crisis.index("struct MedicineSupportCard")]
        with tempfile.TemporaryDirectory() as tmp:
            main = Path(tmp) / "main.swift"
            source = TEST.replace("// STORE", storage).replace("// COLLECT", collect).replace("// DRAW", draw)
            source = source.replace("// STOP_MEMORY", stops)
            main.write_text(source.replace("// REMEMBER", remember) + "\n" + support)
            exe = str(Path(tmp) / "revoke")
            source = [V13 / x for x in ("Elder/ElderPath.swift", "Elder/ElderRelief.swift", "OnboardingConfig.swift", "PracticeProgress.swift")]
            build = subprocess.run(["swiftc", *source, main, "-o", exe], capture_output=True, text=True)
            self.assertEqual(build.returncode, 0, build.stderr[-2200:])
            for args, expected in [([], "ok"), (["restart"], "restart ok")]:
                run = subprocess.run([exe, *args], cwd=tmp, capture_output=True, text=True)
                self.assertEqual(run.returncode, 0, run.stderr[:900])
                self.assertEqual(run.stdout.strip(), expected)

    @unittest.skipUnless(shutil.which("swiftc"), "Swift compiler unavailable")
    def test_failed_settings_neither_resume_reminders_nor_claim_success(self):
        words = (V13 / "DailyWords.swift").read_text()
        save = words[words.index("    @MainActor private func save() async"):words.index("    private var title:", words.index("    @MainActor private func save() async"))]
        code = """
import Foundation
struct AppState { static let shared = AppState(); var chatGeneration = UUID() }
struct DecisionRecorder {
    static let shared = DecisionRecorder()
    static var available = true
    func account() -> String? { Self.available ? "a" : nil }
}
enum ChatClient { static func currentOwner() -> String? { "a" } }
@MainActor enum ElderMemory {
    static var allowed = true, refuse = false
    static func setDelegation(_ allow: Bool, for person: String) -> Bool {
        allowed = allow && !refuse
        return !refuse
    }
}
@MainActor enum ReminderPlanner {
    static var isPaused = true, replans = 0
    static func setPaused(_ paused: Bool) { isPaused = paused }
    static func replanBells(for person: String) { replans += 1 }
    static func scheduleNextDays() { preconditionFailure("unexpected schedule") }
}
struct NotificationScheduler {
    static let shared = NotificationScheduler()
    func requestAuthorizationIfNeeded() async -> Bool { preconditionFailure("unexpected permission prompt") }
}
struct UNUserNotificationCenter {
    static func current() -> Self { Self() }
    func notificationSettings() async -> Self { Self() }
    var authorizationStatus = false
}
@MainActor final class Settings {
    let generation = AppState.shared.chatGeneration
    var saving = false, agreed = false, saveFailed = false, authorization = false
    var auto = true, lets = false, savedTimes = true
    var plan: Settings { self }
    func save(for owner: String) -> Bool { savedTimes }
    func dismiss() { preconditionFailure("unexpected close") }
    func apply() async { await save() }
""" + save + """
}
@main enum Test {
    @MainActor static func main() async {
        // A guest can have a memory key even when the clock's account key is unavailable.
        for (saved, available) in [(true, true), (false, true), (true, false)] {
            DecisionRecorder.available = available
            for refuse in [true, false] where refuse || !saved || !available {
                for choice in [(false, true), (true, true), (true, false)] {
                    let view = Settings()
                    (view.auto, view.lets) = choice
                    view.savedTimes = saved
                    let grant = view.auto && view.lets
                    ElderMemory.allowed = !grant
                    ElderMemory.refuse = refuse
                    ReminderPlanner.replans = 0
                    await view.apply()
                    precondition(!ElderMemory.allowed, "permission remained active after failed settings")
                    precondition(!view.saving && view.saveFailed && !view.agreed)
                    precondition(ReminderPlanner.isPaused)
                    precondition(ReminderPlanner.replans == (grant ? 0 : 1))
                }
            }
        }
    }
}
"""
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "Settings.swift"
            path.write_text(code)
            exe = Path(tmp) / "verify"
            build = subprocess.run(["swiftc", "-parse-as-library", path, "-o", exe], capture_output=True, text=True)
            self.assertEqual(build.returncode, 0, build.stderr[-2200:])
            run = subprocess.run([exe], capture_output=True, text=True)
            self.assertEqual(run.returncode, 0, run.stderr[:900])
