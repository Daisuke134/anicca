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
enum ElderRecord { static let activeStarts: [Date] = [] }
enum V13Analytics {
    static var reports = 0
    static func bell(_ value: ElderMemory.Rung) { reports += 1 }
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
    precondition(current.plan == nil && current.draw(on: day) == nil)
    precondition(!current.asksPlan(on: day) && load(b).lots == true)
}

func collect() {
    let now = Date(), person = ChatClient.currentOwner()
    var memory = load(a)
    // COLLECT
}

let file = URL(fileURLWithPath: "pause.json")
let eraseFile = URL(fileURLWithPath: "erase.json")
let journalFile = URL(fileURLWithPath: "journal.json")
let generation = UUID()
func journal(_ person: String) -> PracticeLog? {
    PracticeLog(owner: person, generation: generation, defaults: db)
}
if CommandLine.arguments.last == "journal-restart" {
    db.values = try JSONDecoder().decode([String: Data].self, from: Data(contentsOf: journalFile))
    db.reject = [a]
    precondition(journal(a) == nil && !choose(true, a))
    precondition(journal(b)?.days[day]?.deeds == 3 && load(b).lots == true)
    db.reject = []
    precondition(journal(a)?.days.isEmpty == true && db.values[a] == nil)
    precondition(db.values[stopped] == nil && load(a).lots == nil)
    print("journal erased")
    exit(0)
}
if CommandLine.arguments.last == "erase-restart" {
    db.values = try JSONDecoder().decode([String: Data].self, from: Data(contentsOf: eraseFile))
    let stale = try JSONDecoder().decode(ElderMemory.self, from: db.values[key]!)
    precondition(stale.weekConsent != nil && stale.weekPractice != nil)
    db.reject = [key]
    checkStopped(stale.lotRevision)
    precondition(!choose(true, a) && !choose(false, a))
    db.reject = []
    precondition(load(a).weekConsent == nil && load(b).lots == true)
    precondition(db.values[key] == nil && db.values[stopped] == nil, "erase must retry after restart")
    precondition(!stale.save(for: a))
    precondition(choose(true, a) && load(a).weekPractice == nil)
    print("erased")
    exit(0)
}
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
    precondition(new.plan == nil && new.draws?[day]?.assignments == nil)
    precondition(!stale.save(for: a))
    precondition(load(a).lotRevision == new.lotRevision)
}
// A different key can fail even if deleting the AI consent succeeds.
let other = try JSONEncoder().encode([day: PracticeLog.Day(deeds: 3)])
db.values[b] = other
let journalKeys = [a, a + ".closed", a + ".reachedSeven"]
for blocked in journalKeys {
    for k in journalKeys { db.values[k] = other }
    precondition(choose(false, a) && journal(a)?.days[day]?.deeds == 3)
    precondition(choose(true, a))
    var stale = journal(a)!
    db.reject = [blocked]
    PracticeLog.erase(for: a, defaults: db)
    precondition(journal(a) == nil, "failed partial erase exposed the journal")
    precondition(!stale.save(.init(deeds: 2), for: day, current: generation))
    precondition(!choose(true, a) && load(a).lots != true)
    precondition(journal(b)?.days[day]?.deeds == 3 && load(b).lots == true)
    if blocked == a { try JSONEncoder().encode(db.values).write(to: journalFile) }
    db.reject = []
    precondition(load(a).lots == nil && journal(a)?.days.isEmpty == true)
    precondition(journalKeys.allSatisfy { db.values[$0] == nil } && db.values[stopped] == nil)
}
// Simulate a partial erase after the practice log was already removed.
for rejected in [Set([key]), Set([key, stopped])] {
    precondition(ElderMemory.setDelegation(true, for: a, weekly: true, day: day))
    var live = load(a)
    live.weekPractice = Data([7])
    precondition(live.save(for: a))
    db.reject = rejected
    ElderMemory.erase(for: a)
    checkStopped(live.lotRevision)
    precondition(load(a).weekConsent == nil && load(a).weekPractice == nil)
    if rejected == [key] {
        precondition(db.values[stopped] != nil)
        try JSONEncoder().encode(db.values).write(to: eraseFile)
    }
    db.reject = []
    precondition(!live.save(for: a))
    precondition(load(a).lots == nil && load(b).lots == true)
    precondition(db.values[key] == nil && db.values[stopped] == nil)
}
precondition(choose(true, a))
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
// Also wait for confirmation before counting a result that had no lottery.
var usual = load(a)
usual.rung = (0..<6).map { i in
    .init(at: Date().addingTimeInterval(-7400 - Double(i)), kind: "usual", text: "bell", minute: i, why: "usual")
}
precondition(usual.save(for: a))
db.reject = [key]
collect()
collect()
let beforeRecovery = V13Analytics.reports
db.reject = []
collect()
collect()
ElderMemory.erase(for: a)
let restored = allowed.save(for: a)
precondition(!restored && beforeRecovery == 0 && V13Analytics.reports == 6,
             "unexpected results before recovery: \(beforeRecovery), total: \(V13Analytics.reports), stale write: \(restored)")
precondition(load(a).lots == nil && load(b).lots == true)
precondition(!db.values.keys.contains(where: { $0.hasPrefix(key) }))
print("ok")
'''


class ElderRevoke(unittest.TestCase):
    @unittest.skipUnless(shutil.which("swiftc"), "Swift compiler unavailable")
    def test_persistence_failure_never_restores_the_previous_permission(self):
        record = (V13 / "Elder/ElderRecord.swift").read_text()
        tabs = (V13 / "MainTabsView.swift").read_text()
        journal = (tabs[tabs.index("struct PracticeLog {"):tabs.index("    static func storageKey(for owner:")]
                   + "    static func storageKey(for owner: String?) -> String? { owner }\n"
                   + tabs[tabs.index("    static func erase(for owner:"):tabs.index("    func isClosed(")] + "}\n")
        storage = (journal + record[record.index("extension ElderMemory {"):]).replace("UserDefaults", "TestDefaults")
        planner = (V13 / "OnboardingState.swift").read_text()
        start = planner.index("            let results = memory.takeRung(now: now")
        collect = planner[start:planner.index("            let words = DailyWordPlan.effective(", start)]
        crisis = (V13 / "CrisisSupport.swift").read_text()
        support = crisis[crisis.index("enum MedicineSupport"):crisis.index("struct MedicineSupportCard")]
        with tempfile.TemporaryDirectory() as tmp:
            main = Path(tmp) / "main.swift"
            main.write_text(TEST.replace("// STORE", storage).replace("// COLLECT", collect) + "\n" + support)
            exe = str(Path(tmp) / "revoke")
            source = [V13 / x for x in ("Elder/ElderPath.swift", "Elder/ElderRelief.swift", "OnboardingConfig.swift")]
            build = subprocess.run(["swiftc", *source, main, "-o", exe], capture_output=True, text=True)
            self.assertEqual(build.returncode, 0, build.stderr[-2200:])
            for args, expected in [([], "ok"), (["restart"], "restart ok"), (["erase-restart"], "erased"),
                                   (["journal-restart"], "journal erased")]:
                run = subprocess.run([exe, *args], cwd=tmp, capture_output=True, text=True)
                self.assertEqual(run.returncode, 0, run.stderr[:900])
                self.assertEqual(run.stdout.strip(), expected)

    def test_failed_settings_do_not_claim_success_or_resume_reminders(self):
        words = (V13 / "DailyWords.swift").read_text()
        save = words.split("private func save() async {", 1)[1].split("\n    }", 1)[0]
        self.assertLess(save.index("ElderMemory.setDelegation("), save.index("saveFailed = true"))
        self.assertLess(save.index("saveFailed = true"), save.index("ReminderPlanner.setPaused(false)"))
        self.assertLess(save.index("saveFailed = true"), save.index("requestAuthorizationIfNeeded()"))
        self.assertIn("ReminderPlanner.replanBells(for: person)", save)
        self.assertLess(save.index("requestAuthorizationIfNeeded()"), save.index("dismiss()"))
        self.assertEqual(words.count("if saveFailed {"), 2)
        prompt = words.split("struct ElderTimesView: View", 1)[1].split("struct DailyWordsView: View", 1)[0]
        failure = prompt.split("if saveFailed {", 1)[1].split("}", 1)[0]
        self.assertIn("ElderBellList.saveError", failure)
        self.assertIn('Button(ElderScript.ui("close"), action: onDone)', failure)
