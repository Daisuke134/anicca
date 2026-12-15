"""Exercise the production survey handoff with no StoreKit or analytics connection."""
from pathlib import Path
import shutil
import subprocess
import unittest

V13 = Path(__file__).resolve().parents[2] / "aniccaios/V13"
UI = (V13 / "ClingingSurvey.swift").read_text()
ANALYTICS = (V13 / "V13Analytics.swift").read_text()
RECORDER = (V13 / "DecisionRecorder.swift").read_text()


class SurveyPrivacyTests(unittest.TestCase):
    def test_local_and_decline_are_private(self):
        self.assertNotIn("clingingSurveySkipped", UI + ANALYTICS)
        self.assertIn("submit(share: false)", UI)
        self.assertIn("submit(share: true)", UI)
        self.assertIn("ClingingSurvey.saveResponse(response)", UI)
        self.assertIn("if share, let permission", UI)
        self.assertNotIn("Aggregated anonymously", UI)
        self.assertGreaterEqual(UI.count("Mixpanel"), 6)

    def test_production_and_consent_binding(self):
        self.assertIn("#if DEBUG || targetEnvironment(simulator)", UI)
        self.assertIn("case .verified(let transaction)", UI)
        self.assertIn("transaction.environment == .production", UI)
        self.assertIn("isSynthetic: !production", UI)
        self.assertIn("permission = initial", UI)
        self.assertIn("consentRevision = UUID()", RECORDER.split("func setConsent(")[1])
        self.assertIn("guard let key = scope, state(key)?.consent == true", RECORDER)
        self.assertIn("current: DecisionRecorder.shared.surveyPermission", ANALYTICS)

    @unittest.skipUnless(shutil.which("swift"), "Swift required")
    def test_all_sharing_combinations(self):
        self.assertIn("struct SurveyPermission", RECORDER)
        policy = RECORDER.split("struct SurveyPermission", 1)[1].split("private var consentRevision", 1)[0]
        swift = "import Foundation\nstruct SurveyPermission" + policy + """
let epoch = UUID()
let initial = SurveyPermission(owner: "A", revision: epoch)
let states: [SurveyPermission?] = [nil, initial, .init(owner:"B", revision:epoch),
                                   .init(owner:"A", revision:UUID())]
for (i, state) in states.enumerated() {
    for synthetic in [true, false] {
        precondition(initial.allows(current: state, synthetic: synthetic) == (i == 1 && !synthetic))
    }
}
"""
        subprocess.run(["swift", "-"], input=swift, text=True, check=True)

    @unittest.skipUnless(shutil.which("swift"), "Swift required")
    def test_actual_submission_and_analytics_boundary(self):
        """Exercise the real submit and handoff methods with in-memory spies."""
        policy = RECORDER.split("    struct SurveyPermission", 1)[1].split("private var consentRevision", 1)[0]
        handoff = ANALYTICS[ANALYTICS.index("    static func clingingSurveySubmitted("):]
        submit = UI[UI.index("    private func submit(share:"):].split("\n}", 1)[0]
        swift = """
import Foundation
class DecisionRecorder {
    static let shared = DecisionRecorder()
    var surveyPermission: SurveyPermission?
    struct SurveyPermission""" + policy + """
}
struct ClingingSurveyResponse {
    let overall, clingingRelief, silenceAwareness: String
    let isSynthetic: Bool
}
enum ClingingSurvey {
    static var saved: [ClingingSurveyResponse] = []
    static func saveResponse(_ response: ClingingSurveyResponse) { saved.append(response) }
}
typealias MixpanelType = String
class AnalyticsManager {
    static let shared = AnalyticsManager()
    enum Event { case feedbackFormSubmitted }
    var calls = [[String:String]]()
    func track(_ event: Event, properties: [String:String]) { calls.append(properties) }
}
enum V13Analytics {
    static let flow = "v13"
""" + handoff + """
class Sheet {
    var submitted = false
    let overall: String? = "okay", clingingRelief: String? = "made_worse"
    let silenceAwareness: String? = "too_much"
    let surface = "card"
    var onSubmitted: (() -> Void)?
    var production = false
    var permission: DecisionRecorder.SurveyPermission?
    func tap(_ share: Bool) { submit(share: share) }
""" + submit + """
}
let first = DecisionRecorder.SurveyPermission(owner:"A", revision:UUID())
let participants: [DecisionRecorder.SurveyPermission?] = [
    nil, first, .init(owner:"B", revision:first.revision), .init(owner:"A", revision:UUID())
]
for current in participants {
    for production in [false, true] {
        for share in [false, true] {
            for initial in [nil, first] {
                ClingingSurvey.saved = []
                AnalyticsManager.shared.calls = []
                DecisionRecorder.shared.surveyPermission = current
                let sheet = Sheet()
                sheet.production = production
                sheet.permission = initial
                sheet.tap(share)
                sheet.tap(true)
                precondition(ClingingSurvey.saved.count == 1)
                precondition(ClingingSurvey.saved[0].isSynthetic == !production)
                let allow = production && share && initial == first && current == first
                let calls = AnalyticsManager.shared.calls
                precondition(calls.count == (allow ? 1 : 0))
                if allow {
                    precondition(calls[0] == ["flow":"v13", "survey_kind":"clinging_v1",
                        "overall":"okay", "clinging_relief":"made_worse",
                        "silence_awareness":"too_much", "surface":"card"])
                }
            }
        }
    }
}
"""
        subprocess.run(["swift", "-"], input=swift, text=True, check=True)
