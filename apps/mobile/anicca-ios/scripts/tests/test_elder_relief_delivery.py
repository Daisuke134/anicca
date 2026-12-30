"""Exercise the launch-to-check-in contract without a store account."""
import plistlib
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parents[2] / "aniccaios"
ANALYTICS = (APP / "Services/AnalyticsManager.swift").read_text()
ROOM = (APP / "V13/Elder/ElderRoomView.swift").read_text()
VIEW = (APP / "V13/Elder/ElderReliefView.swift").read_text()


class ElderDelivery(unittest.TestCase):
    @unittest.skipUnless(shutil.which("swift"), "Swift runtime is unavailable")
    def test_only_the_signed_trial_build_matches(self):
        source = ANALYTICS[ANALYTICS.index("    static func validationSHA("):
                           ANALYTICS.index("    var elderTestBuild:")]
        fixture = """import Foundation
enum Trial {
""" + source + """
}
let sha = String(repeating: "a", count: 40)
let flag = "1.14.0:99:" + sha
let info = ["AniccaValidationSHA": sha, "CFBundleVersion": "99", "CFBundleShortVersionString": "1.14.0",
            "AniccaElderReliefTrial": flag]
precondition(Trial.elderTrialSHA(info) == sha)
for key in info.keys {
    var missing = info
    missing[key] = nil
    precondition(Trial.elderTrialSHA(missing) == nil)
    for wrong in ["", "other", "$(UNSET)", info[key]! + "0"] {
        missing[key] = wrong
        precondition(Trial.elderTrialSHA(missing) == nil)
    }
}
var malformed = info
malformed["AniccaValidationSHA"] = String(repeating: "x", count: 40)
malformed["AniccaElderReliefTrial"] = "1.14.0:99:" + malformed["AniccaValidationSHA"]!
precondition(Trial.elderTrialSHA(malformed) == nil)
"""
        with tempfile.TemporaryDirectory() as folder:
            script = Path(folder) / "main.swift"
            script.write_text(fixture)
            subprocess.run(["swift", str(script)], check=True)
        with (APP / "Info.plist").open("rb") as source_plist:
            self.assertEqual(plistlib.load(source_plist)["AniccaElderReliefTrial"], "$(ANICCA_ELDER_RELIEF_TRIAL)")
        self.assertIn("Self.elderTrialSHA(Bundle.main.infoDictionary", ANALYTICS)
        self.assertIn("Text(ElderReliefCopy.trialNotice)", VIEW)

    @unittest.skipUnless(shutil.which("swift"), "Swift runtime is unavailable")
    def test_stale_analytics_owner_never_allows_sharing(self):
        prop = ANALYTICS[ANALYTICS.index("    var elderTestBuild:"):ANALYTICS.index("    private var context:")]
        fixture = """import Foundation
enum ChatClient {
    enum Owner { case member(String), guest(String) }
    static var current: Owner?
    static func currentOwner() -> Owner? { current }
}
enum Mixpanel {
    static var id = ""
    static func mainInstance() -> (distinctId: String, unused: Bool) { (id, false) }
}
struct Analytics {
    var verifiedStore: String? = "sandbox"
    var validationCandidate: String? = "trial"
    var identifiedID: String? = "one"
""" + prop + """
}
var a = Analytics()
Mixpanel.id = "one"
ChatClient.current = .guest("one")
precondition(a.elderTestBuild == nil)
ChatClient.current = nil
precondition(a.elderTestBuild == nil)
ChatClient.current = .member("two")
precondition(a.elderTestBuild == nil)
Mixpanel.id = "two"
precondition(a.elderTestBuild == nil)
a.identifiedID = "two"
precondition(a.elderTestBuild == "trial")
Mixpanel.id = "one"
precondition(a.elderTestBuild == nil)
Mixpanel.id = "two"
a.verifiedStore = "production"
precondition(a.elderTestBuild == nil)
a.verifiedStore = "sandbox"
a.identifiedID = nil
precondition(a.elderTestBuild == nil)
"""
        with tempfile.TemporaryDirectory() as folder:
            script = Path(folder) / "main.swift"
            script.write_text(fixture)
            subprocess.run(["swift", str(script)], check=True, capture_output=True)
        self.assertIn("identifiedID = userId", ANALYTICS.split("func identify(userId:")[1].split("func setUserProperties")[0])
        self.assertIn("identifiedID = nil", ANALYTICS.split("func reset()")[1].split("func track(")[0])

    def test_wait_only_for_candidate_and_recheck_conditions_when_store_finishes(self):
        begin = ANALYTICS.split("func beginLaunchMeasurement()")[1].split("func resolveStoreEnvironment")[0]
        self.assertIn("checkingElderBuild = validationCandidate != nil", begin)
        resolve = ANALYTICS.split("func resolveStoreEnvironment()")[1].split("private static let testerAccount")[0]
        self.assertLess(resolve.index("defer"), resolve.index("AppTransaction.shared"))
        self.assertLess(resolve.index("checkingElderBuild = false"), resolve.index("post(name: Self.elderBuildResolved"))
        self.assertIn('verifiedStore == "sandbox"', ANALYTICS)
        self.assertIn("AnalyticsManager.elderBuildResolved", ROOM)
        ask = ROOM.split("private func askIfDue(")[1].split("private func arrive(")[0]
        self.assertLess(ask.index("checkingElderBuild"), ask.index("act = .relief"))
        self.assertIn("!RenewalNotice.scheduledToday()", ask)

    def test_open_screens_block_the_question_but_not_explicit_notifications(self):
        ask = ROOM.split("private func askIfDue(")[1].split("private func arrive(")[0]
        arrive = ROOM.split("private func arrive(")[1].split("#if DEBUG")[0]
        for route in (arrive, ask):
            with self.subTest(route=route.splitlines()[0]):
                self.assertIn("act == nil, opened == nil, !showMenu, !showPlans", route.split("else { return }")[0])
        for action in ("flushSoon()", "readOpenedWord()", "record.arrive()"):
            self.assertLess(arrive.index(action), arrive.index("guard act"))

    def test_foreground_uses_incoming_phase_before_claiming_a_visit(self):
        self.assertIn("if phase == .active { arrive(phase) }", ROOM)
        arrive = ROOM.split("private func arrive(_ phase: ScenePhase)")[1].split("struct ElderTracker")[0]
        self.assertIn("guard phase == .active", arrive)
        self.assertEqual(arrive.count("askIfDue(phase)"), 2)
        self.assertIn("private func askIfDue(_ phase: ScenePhase)", ROOM)
        self.assertIn("if $0 == .active { show($0) }", VIEW)
        self.assertIn("private func show(_ phase: ScenePhase)", VIEW)
        self.assertIn("guard phase == .active, !response.isClosed", VIEW)
        self.assertIn("if phase != .active { consent = .local }", VIEW)
        self.assertIn("share = false", VIEW.split(".onChange(of: phase)")[1])
        self.assertIn("offeredBuild = nil", VIEW.split(".onChange(of: phase)")[1])

    def test_view_sharing_is_chosen_before_the_question_appears(self):
        notice, panel = VIEW.split("ElderPanel(title: ElderReliefCopy.prompt")
        self.assertIn("if case .pending = consent", notice)
        for label, choice in [("keepLocal", "false"), ("shareView", "true")]:
            self.assertIn(f"Button(ElderReliefCopy.{label}) {{ choose({choice}) }}", notice)
        self.assertNotIn("show(phase)", notice)
        self.assertIn(".onAppear { show(phase) }", panel)
        self.assertIn("if offeredBuild != nil", panel.split("Toggle(ElderReliefCopy.share")[0])
        show = panel.split("private func show(")[1].split("private func submit(")[0]
        send = show.index("V13Analytics.offered(question, textOnly: true)")
        for gate in ["guard !presented", "guard claimed", "offeredBuild = consent.takeBuild(",
                     "if offeredBuild != nil"]:
            self.assertLess(show.index(gate), send)
        self.assertEqual(VIEW.count("V13Analytics.offered("), 1)

    def test_no_extra_answer_fields_or_identity_drift(self):
        self.assertIn("ChatClient.currentOwner() == owner", VIEW)
        self.assertIn("AppState.shared.chatGeneration == generation", VIEW)
        self.assertIn("memory.firstDay == firstDay && memory.worry == worry", VIEW)
        self.assertIn("private var share = false", VIEW)
        submit = VIEW.split("private func submit(")[1]
        post = submit.index("V13Analytics.answered(question, answer.rawValue)")
        for guard in ["response.submit(answer)", "visit.current(ElderMemory.load", "response.shareable(optedIn: share"]:
            self.assertLess(submit.index(guard), post)
        self.assertNotIn(".track(", VIEW)
