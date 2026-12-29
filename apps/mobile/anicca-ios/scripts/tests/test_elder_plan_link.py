"""Check only existing event paths. The real plan decoder and consent checks run in test_elder_path."""
import unittest
import subprocess
import tempfile
from pathlib import Path

APP = Path(__file__).resolve().parents[2] / "aniccaios"
ROOM = (APP / "V13/Elder/ElderRoomView.swift").read_text()
SIT = (APP / "V13/Elder/ElderPractices.swift").read_text().split("struct ElderDeedView")[0]
EVENTS = (APP / "V13/V13Analytics.swift").read_text()


class PlanLink(unittest.TestCase):
    def test_only_visible_home_sit_and_its_choices(self):
        self.assertIn("offer == .sit, habit == nil", ROOM)
        self.assertIn("scenePhase == .active, !showMenu", ROOM)
        self.assertIn("lengthExposure = exposure", ROOM)
        self.assertIn('case "sit": lengthExposure = nil', ROOM)
        self.assertIn("respond(plan().untilStop, to: exposure)", ROOM)
        self.assertIn("respond(plan(chosenMinutes: minutes), to: lengthExposure)", ROOM)
        self.assertIn("respond(plan(), to: exposure)", ROOM)
        self.assertNotIn("respond(", ROOM.split("V13MenuSheet(", 1)[1].split(".sheet(", 1)[0])

    def test_late_plan_refreshes_the_offer_without_repeating_audio(self):
        record = (APP / "V13/Elder/ElderRecord.swift").read_text()
        self.assertIn("publisher(for: PracticeLog.changed)", record)
        self.assertIn("self?.reload(ifChanged: true)", record)
        audio, task = ROOM.split(".task(id: [homeLine, opened, offeredPlanID])", 1)
        self.assertIn('let wait = ElderVoice.shared.say(homeLine)', audio)
        self.assertNotIn("ElderVoice.shared.say", task.split("private var offeredPlanID", 1)[0])
        self.assertLess(task.index("600_000_000"), task.index("V13Analytics.offered(offer"))
        self.assertIn("return made.planID", task)

    def test_measurement_never_changes_which_sit_opens(self):
        self.assertIn("if ElderPath.opens(minutes, deep: deep) { respond(plan(chosenMinutes: minutes), to: lengthExposure) } else { deepen() }", ROOM)
        path = (APP / "V13/Elder/ElderPath.swift").read_text()
        def block(source, name):
            start = source.index("    " + name)
            return source[start:source.index("\n    }", start) + 7]
        code = """
import Foundation
enum ElderPath {
    struct WorkLength { let kind: String; let minutes: Int; let wentOn: Bool }
""" + block(path, "struct Sit: Equatable") + """
}
enum ElderPlan {
    struct Exposure: Equatable {
        let id = UUID()
        func choice(_ sit: ElderPath.Sit) -> String { sit.minutes == 5 ? "accepted" : "changed" }
    }
}
enum ElderRecord {
    static var allowed = true
    static func permits(_ shown: ElderPlan.Exposure) -> Bool { allowed }
}
class Home {
    enum Act: Equatable { case sit(ElderPath.Sit) }
    var act: Act?
    let exposure = ElderPlan.Exposure()
    var eligibleOffer = true
    func plan() -> ElderPath.Sit { .init(kind: "breath", minutes: 5, full: 15) }
""" + block(ROOM, "private func respond(") + block(ROOM, "private func sit(") + """
    func check(_ selection: ElderPath.Sit, shown: ElderPlan.Exposure?, linked: Bool) {
        sit(selection)
        let original = act
        act = nil
        respond(selection, to: shown)
        guard case .sit(var opened) = act else { fatalError("no sit") }
        precondition(opened.exposure == (linked ? exposure : nil))
        opened.exposure = nil
        precondition(original == .sit(opened))
    }
}
let home = Home()
for selection in [home.plan(), home.plan().untilStop, ElderPath.Sit(kind: "mind", minutes: 10, full: 20, chosen: true)] {
    ElderRecord.allowed = true
    home.eligibleOffer = true
    home.check(selection, shown: home.exposure, linked: true)
    home.check(selection, shown: nil, linked: false)
    home.check(selection, shown: .init(), linked: false)
    home.eligibleOffer = false
    home.check(selection, shown: home.exposure, linked: false)
    home.eligibleOffer = true
    ElderRecord.allowed = false
    home.check(selection, shown: home.exposure, linked: false)
}
"""
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "main.swift"
            source.write_text(code)
            subprocess.run(["swift", source], cwd=tmp, check=True)

    def test_no_start_before_running_or_result_before_30_seconds(self):
        self.assertIn("if case .sit(let plan) = act, plan.exposure != nil { return }", ROOM)
        order = ["await sitting.begin()", "sitting.phase == .running", "sitting.sittingID != nil",
                 "ElderRecord.permits", "V13Analytics.started"]
        start = SIT[SIT.index("await sitting.begin()"):]
        self.assertEqual([start.index(x) for x in order], sorted(start.index(x) for x in order))
        self.assertIn("if sitting.phase == .running { count(sitting.stop(), interrupted: true) }", SIT)
        end = SIT.split("ElderRecord.endSitting(", 1)[1]
        self.assertLess(end.index("if seconds >= 30"), end.index("ElderRecord.permits"))
        self.assertIn("result: result", end)
        self.assertNotIn("sittingID", EVENTS)

    def test_leaving_mid_sit_keeps_time_without_advancing_the_next_offer(self):
        path = (APP / "V13/Elder/ElderPath.swift").read_text()
        method = path[path.index("    mutating func addSit("):].split("\n    }", 1)[0] + "\n    }"
        record = SIT.split("let minutes = record.sat(seconds: seconds, finished: ", 1)[1].split(")\n", 1)[0]
        code = """
struct Memory {
    var spareDay: String?, historySpareSeconds: Int?, lastSitDay: String?
    var spareSeconds = 0, sitDays = 0
""" + method + """
}
var memory = Memory()
func recordSit(early: Bool, interrupted: Bool) {
    let plan = (more: false, minutes: 5)
    let logged = memory.addSit(seconds: 60, on: "today", finished: """ + record + """)
    precondition(logged == (1, 1))
}
recordSit(early: false, interrupted: true)
print(memory.sitDays)
recordSit(early: true, interrupted: true)
print(memory.sitDays)
recordSit(early: false, interrupted: false)
print(memory.sitDays)
"""
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "main.swift"
            source.write_text(code)
            run = subprocess.run(["swift", source], cwd=tmp, capture_output=True, text=True)
            self.assertEqual(run.returncode, 0, run.stderr[:1200])
            self.assertEqual(run.stdout.splitlines(), ["0", "0", "1"])

    def test_plan_title_shows_the_kind_and_minutes_in_each_language(self):
        path = (APP / "V13/Elder/ElderPath.swift").read_text()
        languages = (APP / "V13/OnboardingConfig.swift").read_text().split("enum StepKind", 1)[0]
        title = ROOM[ROOM.index("    private func sitTitle("):ROOM.index("    private func main(")]
        self.assertIn("main(sitTitle(plan())) { respond(plan(), to: exposure) }", ROOM)
        code = languages + path[path.index("struct ElderLine:"):path.index("enum ElderScript")] + """
let rows = try JSONDecoder().decode([ElderLine].self, from: Data(contentsOf: URL(fileURLWithPath: CommandLine.arguments[1])))
func ui(_ name: String) -> String { rows.first { $0.id == "ui." + name }!.text }
enum ElderPath { struct Sit { let kind: String; let minutes: Int; let isWork = false } }
struct Home {
    var offeredPlanID: String? = "example"
    var act: String?
""" + title + """
    func check() {
        for kind in ["breath", "body", "feel", "mind", "kind", "just", "rest"] {
            let label = sitTitle(.init(kind: kind, minutes: 5))
            let name = ui("t." + kind)
            if name.isEmpty || !label.contains(name) || !label.contains("5 " + ui("minutes")) {
                print(L10n.lang, kind, label)
            }
        }
    }
    func checkUnlinked() {
        precondition(sitTitle(.init(kind: "rest", minutes: 5)) == ui("liedown"))
        precondition(sitTitle(.init(kind: "breath", minutes: 5)).hasPrefix(ui("sit")))
    }
}
for language in L10n.supportedLocales {
    L10n.lang = language
    Home().check()
    Home(offeredPlanID: nil).checkUnlinked()
    Home(act: "sermon").checkUnlinked()
}
"""
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "main.swift"
            source.write_text(code)
            run = subprocess.run(["swift", source, APP / "V13/Elder/elder-script.json"],
                                 cwd=tmp, capture_output=True, text=True)
            self.assertEqual(run.returncode, 0, run.stderr[:900])
            self.assertEqual(run.stdout.splitlines(), [])

    def test_event_ids_and_results_offline(self):
        manager = (APP / "Services/AnalyticsManager.swift").read_text()
        ids = manager[manager.index("        let link = event == .elderOffer"):manager.index('        merged["event_timestamp"]')]
        def method(start):
            pos = EVENTS.index(start)
            return EVENTS[pos:EVENTS.index("\n    }", pos) + 7]
        code = """
import Foundation
protocol MixpanelType {}
extension String: MixpanelType {}
extension Int: MixpanelType {}
enum Event { case elderPlan, elderOffer, elderScene, elderPractice }
struct ElderPath { struct Sit { let kind = "breath" } }
struct ElderPlan {
    let planID: String?, teaching = "t", model = "m", bells = [Int]()
    let sit = (kind: "breath", minutes: 3)
    struct Exposure {
        let id = UUID(), planID: String
        func choice(_ sit: ElderPath.Sit) -> String { "accepted" }
    }
}
class AnalyticsManager {
    static let shared = AnalyticsManager()
    var rows = [[String: MixpanelType]]()
    func track(_ event: Event, properties: [String: MixpanelType]) {
        var merged = properties
""" + ids + """
        rows.append(merged)
    }
}
enum Analytics {
    static let flow = "v13", elderVoice = "off"
""" + EVENTS[EVENTS.index("    typealias SitResult"):EVENTS.index("    /// 音のワークの結果")] + method("    static func offered(") + method("    static func planned(") + """
}
let plan = UUID().uuidString.lowercased()
let exposure = ElderPlan.Exposure(planID: plan)
Analytics.planned(ElderPlan(planID: plan), practiceDays: 1)
Analytics.offered("sit", exposure: exposure)
let first = Analytics.started(.init(), exposure: exposure)
Analytics.practiced(.sit, result: (exposure, first, true))
let second = Analytics.started(.init(), exposure: exposure)
Analytics.practiced(.sit, result: (exposure, second, false))
Analytics.planned(ElderPlan(planID: nil), practiceDays: 1)
Analytics.offered("sit")
Analytics.practiced(.sit)
let rows = AnalyticsManager.shared.rows
precondition(rows.count == 9 && Set(rows.compactMap { $0["event_id"] as? String }).count == 9)
precondition(rows.prefix(6).allSatisfy { $0["plan_id"] as? String == plan })
precondition(rows[1]["event_id"] as? String == exposure.id.uuidString)
precondition(rows[1...5].allSatisfy { $0["exposure_id"] as? String == exposure.id.uuidString })
for (index, id, outcome) in [(2, first, "interrupted"), (4, second, "completed")] {
    precondition(rows[index]["event_id"] as? String == id.uuidString)
    precondition(rows[index]["choice"] as? String == "accepted")
    precondition(rows[index]["practice_id"] as? String == id.uuidString)
    precondition(rows[index+1]["practice_id"] as? String == id.uuidString)
    precondition(rows[index+1]["outcome"] as? String == outcome)
}
precondition(rows.suffix(3).allSatisfy { $0["plan_id"] == nil && $0["exposure_id"] == nil && $0["practice_id"] == nil })
"""
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "main.swift"
            source.write_text(code)
            subprocess.run(["swift", source], check=True, cwd=tmp)

    def test_launch_waits_then_rechecks_permission_before_dispatch(self):
        manager = (APP / "Services/AnalyticsManager.swift").read_text()
        queue = manager[manager.index("    private var launchEvents:"):manager.index("    static let elderBuildResolved")]
        methods = manager[manager.index("    func track(_ event:"):manager.index("    func trackScreenViewed(")]
        methods = "\n".join(line for line in methods.splitlines() if "logger.debug(" not in line)
        events = manager.split("enum AnalyticsEvent: String {", 1)[1].split("\n}", 1)[0]
        code = """
import Foundation
typealias MixpanelType = Any
enum AnalyticsEvent: String {
""" + events + """
}
enum ChatClient { typealias Owner = String; static func currentOwner() -> String? { "A" } }
class AppState { static let shared = AppState(); var chatGeneration = UUID() }
struct DailyWordPlan { static var current: DailyWordPlan?; let own: Int? }
enum ElderRecord { static func dayKey() -> String { "today" } }
enum L10n { static let lang = "en" }
struct Plan { var day = "today"; var planID: String? = "id"; var isFit = true }
struct ElderMemory {
    static var saved = ElderMemory()
    var lots: Bool? = true
    var lotRevision: UUID? = UUID()
    var plan: Plan? = Plan()
    static func load(for owner: String) -> Self { saved }
}
enum ElderPath {
    static func planned(_ memory: ElderMemory, on: String, lang: String) -> Plan? {
        memory.lots == true ? memory.plan : nil
    }
}
enum V13Analytics { static let firstObservedOpenKey = "unused" }
class Mixpanel {
    static let sink = Mixpanel()
    static func mainInstance() -> Mixpanel { sink }
    var rows = [[String: Any]]()
    func track(event: String, properties: [String: Any]) { rows.append(properties) }
}
class Manager {
    var context: [String: Any] = ["app_environment": "unknown"]
""" + queue + methods + """
    func begin() { launchEvents = [] }
    func flush(_ store: String) { context["app_environment"] = store; flushLaunchEvents() }
}
let m = Manager(), sink = Mixpanel.sink
let props = ["flow": "v13", "plan_id": "id"]
func submit() {
    for event: AnalyticsEvent in [.elderPlan, .elderOffer, .elderScene, .elderPractice] {
        m.track(event, properties: props)
    }
}
m.begin(); submit(); precondition(sink.rows.isEmpty)
m.flush("production")
precondition(sink.rows.count == 4)
for row in sink.rows {
    precondition(row["app_environment"] as? String == "production")
    precondition(row["time"] as? Int == row["event_timestamp"] as? Int)
}
sink.rows = []
m.begin(); submit(); m.flush("unknown"); submit()
precondition(sink.rows.isEmpty)
m.begin(); submit(); ElderMemory.saved.lots = false; m.flush("production"); submit()
precondition(sink.rows.isEmpty)
ElderMemory.saved.lots = true
m.begin(); submit(); ElderMemory.saved.lotRevision = UUID(); m.flush("production")
precondition(sink.rows.isEmpty)
m.begin(); submit(); AppState.shared.chatGeneration = UUID(); m.flush("production")
precondition(sink.rows.isEmpty)
m.begin(); for _ in 0..<9 { submit() }; precondition(sink.rows.isEmpty)
m.flush("production"); precondition(sink.rows.count == 32)
"""
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "main.swift"
            source.write_text(code)
            run = subprocess.run(["swift", source], cwd=tmp, capture_output=True, text=True)
            self.assertEqual(run.returncode, 0, run.stderr[:1200])
