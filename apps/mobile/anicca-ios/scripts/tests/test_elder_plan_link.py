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
