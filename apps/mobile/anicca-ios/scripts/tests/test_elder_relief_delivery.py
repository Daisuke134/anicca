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
MENU = (APP / "V13/MenuSheet.swift").read_text()
V13 = (APP / "V13/V13Analytics.swift").read_text()


def method(source, head):
    """One member of a type, through its own closing brace."""
    start = source.index("    " + head)
    return source[start:source.index("\n    }\n", start) + len("\n    }\n")]


class ElderDelivery(unittest.TestCase):
    @unittest.skipUnless(shutil.which("swift"), "Swift runtime is unavailable")
    def test_only_the_signed_trial_build_matches(self):
        source = ANALYTICS[ANALYTICS.index("    static func validationSHA("):
                           ANALYTICS.index("    /// 振り返りの答えを結び付けるID")]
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

    @unittest.skipUnless(shutil.which("swift"), "Swift runtime is unavailable")
    def test_stale_analytics_owner_never_allows_sharing(self):
        prop = ANALYTICS[ANALYTICS.index("    var reliefShareID:"):ANALYTICS.index("    private var context:")]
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
precondition(a.reliefShareID == nil)
ChatClient.current = nil
precondition(a.reliefShareID == nil)
ChatClient.current = .member("two")
precondition(a.reliefShareID == nil)
Mixpanel.id = "two"
precondition(a.reliefShareID == nil)
a.identifiedID = "two"
precondition(a.reliefShareID == "two")
Mixpanel.id = "one"
precondition(a.reliefShareID == nil)
Mixpanel.id = "two"
a.validationCandidate = nil
precondition(a.reliefShareID == nil)  // 一般のTestFlight
ChatClient.current = .guest("device")
a.validationCandidate = "trial"
precondition(a.reliefShareID == nil)
a.verifiedStore = "production"
a.validationCandidate = nil
precondition(a.reliefShareID == "two")  // 製品版は、アカウントなしの人も
ChatClient.current = .member("two")
precondition(a.reliefShareID == "two")
ChatClient.current = .member("one")
precondition(a.reliefShareID == nil)
ChatClient.current = nil
precondition(a.reliefShareID == nil)
ChatClient.current = .guest("device")
Mixpanel.id = "one"
precondition(a.reliefShareID == nil)
Mixpanel.id = "two"
a.verifiedStore = nil
a.validationCandidate = "trial"
ChatClient.current = .member("two")
precondition(a.reliefShareID == nil)
a.verifiedStore = "sandbox"
a.identifiedID = nil
precondition(a.reliefShareID == nil)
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
                self.assertIn("act == nil, !showMenu, !showPlans", route.split("else { return }")[0])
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

    def test_consent_buttons_and_take_back_are_wired(self):
        reply = VIEW.split("if let answer = response.answer")[1].split("} else {\n                ElderPanel")[0]
        self.assertIn("if offeredID != nil", reply)
        for text, call in [("Text(ElderReliefCopy.ask)", ""), ("ElderReliefCopy.send", "settle(send: true)"),
                           ("ElderReliefCopy.dontSend", "settle(send: false)")]:
            self.assertIn(text, reply)
            self.assertIn(call, reply)
        self.assertIn("Text(ElderReliefCopy.local)", VIEW)
        self.assertEqual(VIEW.count("V13Analytics."), 1)
        self.assertNotIn(".track(", VIEW)
        self.assertIn("if reliefSent {", MENU)
        self.assertIn("ElderReliefCopy.takeBack)", MENU)
        self.assertIn("reliefSent = ElderMemory.load(for: ChatClient.currentOwner()).relief?.hasSent == true",
                      MENU.split(".onAppear {")[1])

    @unittest.skipUnless(shutil.which("swiftc"), "Swift compiler is unavailable")
    def test_only_an_ok_sends_and_it_can_be_taken_back(self):
        """Run the real answer, consent, analytics and take-back methods with in-memory spies."""
        visit = VIEW[VIEW.index("    struct Visit:"):VIEW.index("    @ObservedObject")]
        fixture = """import Foundation
typealias MixpanelType = Any
enum ChatClient {
    enum Owner: Equatable { case member(String), guest(String) }
    static var owner: Owner? = .guest("device")
    static func currentOwner() -> Owner? { owner }
}
class AppState { static let shared = AppState(); var chatGeneration = UUID() }
struct ElderMemory {
    var firstDay: String? = "2026-12-01", worry: String? = "blame", hardDay: String?
    var relief: ElderRelief? = ElderRelief()
    static var saved = ElderMemory()
    static func load(for owner: ChatClient.Owner?) -> ElderMemory { saved }
}
class ElderRecord {
    static func dayKey() -> String { "2026-12-07" }
    static func remember(_ change: (inout ElderMemory) -> Void) { change(&ElderMemory.saved) }
    func remember(_ change: (inout ElderMemory) -> Void) { Self.remember(change) }
}
class AnalyticsManager {
    static let shared = AnalyticsManager()
    enum Event { case elderOffer, elderAnswer }
    var reliefShareID: String? = "me"
    var calls: [(Event, [String: Any])] = [], people: [String] = []
    func track(_ event: Event, properties: [String: Any]) { calls.append((event, properties)) }
    func setUserProperty(_ key: String, value: Any) { precondition(value as? Bool == true); people.append(key) }
}
enum V13Analytics {
    static let flow = "v13"
""" + method(V13, "static func reliefAnswered(") + method(V13, "static func reliefTakenBack(") + """
}
enum Phase { case active, inactive }
class Screen {
""" + visit.replace("@MainActor", "") + """
    let record = ElderRecord()
    let visit = Visit(owner: .guest("device"), generation: AppState.shared.chatGeneration,
                      firstDay: "2026-12-01", worry: "blame", milestone: 7, today: "2026-12-07")
    var question: String { "relief_7" }
    var phase = Phase.active, presented = true
    var shownAt: Date? = Date(timeIntervalSince1970: 1_000)
    var offeredID: String?
    var response = ElderRelief.Response()
    var done: [Bool] = []
    func onDone(_ hard: Bool) { done.append(hard) }
    func answer(_ a: ElderRelief.Answer?) { submit(a) }
    func press(_ send: Bool) { settle(send: send) }
""" + method(VIEW, "private func submit(") + method(VIEW, "private func settle(") + """
}
class Menu {
    var reliefSent = true
    var reliefTakenBack: Bool?
    func tap() { takeBackRelief() }
""" + method(MENU, "private func takeBackRelief(") + """
}
let analytics = AnalyticsManager.shared
func start() -> Screen {
    ElderMemory.saved = ElderMemory(); analytics.calls = []; analytics.people = []
    analytics.reliefShareID = "me"; ChatClient.owner = .guest("device")
    return Screen()
}
for answer in ElderRelief.Answer.allCases {
    var s = start()
    s.answer(answer)
    precondition(analytics.calls.isEmpty && s.done.isEmpty, "answering sends nothing")
    precondition((ElderMemory.saved.hardDay != nil) == (answer == .heavier), "support does not wait for the choice")
    s.press(false); s.press(true)
    precondition(analytics.calls.isEmpty && s.done == [answer == .heavier])
    precondition(!ElderMemory.saved.relief!.hasSent)

    s = start()
    s.answer(answer); s.press(true); s.press(true)
    precondition(s.done == [answer == .heavier] && analytics.calls.count == 2, "\\(answer)")
    let (offer, sent) = (analytics.calls[0], analytics.calls[1])
    precondition(offer.0 == .elderOffer && Set(offer.1.keys) == ["flow", "offer", "voice", "time"])
    precondition(offer.1["offer"] as? String == "relief_7" && offer.1["time"] as? Int == 1_000_000)
    precondition(sent.0 == .elderAnswer && Set(sent.1.keys) == ["flow", "question", "answer"])
    precondition(sent.1["question"] as? String == "relief_7" && sent.1["answer"] as? String == answer.rawValue)
    precondition(ElderMemory.saved.relief!.sent(as: "me") == ["relief_7"])

    let menu = Menu()
    analytics.reliefShareID = "other"
    menu.tap()
    precondition(analytics.people.isEmpty && menu.reliefTakenBack == false && menu.reliefSent)
    analytics.reliefShareID = nil
    menu.tap()
    precondition(analytics.people.isEmpty && menu.reliefTakenBack == false && menu.reliefSent)
    analytics.reliefShareID = "me"
    menu.tap()
    precondition(analytics.people == ["relief_7_withdrawn"] && menu.reliefTakenBack == true && !menu.reliefSent)
    precondition(!ElderMemory.saved.relief!.hasSent && analytics.calls.count == 2)
}
var skipped = start()
skipped.answer(nil); skipped.press(true)
precondition(analytics.calls.isEmpty && skipped.done == [false])
for change in [{ analytics.reliefShareID = "other" }, { analytics.reliefShareID = nil },
               { ChatClient.owner = .member("other") }, { ElderMemory.saved.worry = nil }] {
    let s = start()
    s.answer(.lighter)
    change()
    s.press(true)
    precondition(analytics.calls.isEmpty && s.done == [false] && ElderMemory.saved.relief?.hasSent != true)
}
let local = start()
analytics.reliefShareID = nil
local.answer(.lighter)
analytics.reliefShareID = "me"
local.press(true)
precondition(analytics.calls.isEmpty, "a build that never asked never sends")
"""
        with tempfile.TemporaryDirectory() as folder:
            script = Path(folder) / "main.swift"
            script.write_text(fixture)
            exe = Path(folder) / "consent"
            subprocess.run(["swiftc", "-swift-version", "5", str(APP / "V13/Elder/ElderRelief.swift"), str(script),
                            "-o", str(exe)], check=True)
            subprocess.run([str(exe)], check=True)

    def test_no_identity_drift(self):
        self.assertIn("ChatClient.currentOwner() == owner", VIEW)
        self.assertIn("AppState.shared.chatGeneration == generation", VIEW)
        self.assertIn("memory.firstDay == firstDay && memory.worry == worry", VIEW)
