"""Exercise the first-minute transition with the real Swift handlers."""
import json
import shutil
import subprocess
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parents[2] / "aniccaios"
VIEW = (APP / "V13/OnboardingView.swift").read_text()


class FirstWhy(unittest.TestCase):
    @unittest.skipUnless(shutil.which("swift"), "requires Swift")
    def test_first_action_after_drop_only_once_during_onboarding(self):
        minute = (APP / "V13/Elder/ElderFirstMinuteView.swift").read_text()
        drop = minute.split("case .drop:", 1)[1].split("case .worry:", 1)[0]
        self.assertIn("flows: true", drop)
        self.assertNotIn("firstWorkCompleted", VIEW + drop)
        worry = minute.split("case .worry:", 1)[1].split("case .level:", 1)[0]
        select = worry.split("{ key in", 1)[1].rsplit("}", 1)[0]
        storage = (APP / "V13/Elder/ElderRecord.swift").read_text().split("extension ElderMemory {", 1)[1]
        key = (APP / "V13/MainTabsView.swift").read_text().split("static func storageKey(for owner:", 1)[1].split("\n    }", 1)[0]
        run = subprocess.run(["swift", "-"], text=True, capture_output=True, input="""
import Foundation
let suite = "test.firstWhy." + UUID().uuidString
let store = UserDefaults(suiteName: suite)!
defer { store.removePersistentDomain(forName: suite) }
enum ChatClient {
    enum Owner { case guest(String), member(String) }
    static var person: Owner? = .guest("one")
    static func currentOwner() -> Owner? { person }
}
enum DecisionRecordBuilder { static func sha256Hex(_ value: String) -> String { value } }
enum PracticeLog {
    static func storageKey(for owner:""" + key + """
    }
}
struct ElderMemory: Codable {}
extension ElderMemory {
""" + storage.replace("UserDefaults = .standard", "UserDefaults = UserDefaults(suiteName: suite)!") + """
enum V13Analytics {
    static var count = 0
    static func firstWorkCompleted() { count += 1 }
    static func answered(_ question: String, _ key: String) {}
}
enum ElderScript { static func ids(_ id: String) -> [String] { [id] } }
class Minute {
    enum Moment: Equatable { case worry, answer([String], after: Int) }
    var moment = Moment.worry
    var asksHeard = false
    var worry = ""
    var record: Minute { self }
    func remember(_ save: (Minute) -> Void) { save(self) }
    func pick(_ key: String) {
""" + select + """
    }
}
for fresh in [false, true] {
    let minute = Minute()
    minute.asksHeard = fresh
    minute.pick("none")
    minute.pick("work")
    precondition(minute.moment != .worry && V13Analytics.count == (fresh ? 1 : 0))
}
func restart(_ user: ChatClient.Owner?, expected: Int) {
    ChatClient.person = user
    let next = Minute()
    next.asksHeard = true
    next.pick("work")
    precondition(next.moment != .worry && V13Analytics.count == expected, "restart, owner or erase")
}
restart(.guest("one"), expected: 1)
restart(nil, expected: 1)
restart(.member("one"), expected: 2)
restart(.guest("one"), expected: 2)
ElderMemory.erase(for: .guest("one"))
restart(.guest("one"), expected: 3)
restart(.member("one"), expected: 3)
precondition(store.persistentDomain(forName: suite)?.values.allSatisfy { $0 is Bool } == true)
""")
        self.assertEqual(run.returncode, 0, run.stderr)

    def test_choices_and_skip_in_each_language(self):
        lines = {r["id"]: r for r in json.loads((APP / "V13/Elder/elder-script.json").read_text())}
        for lang in ("ja", "en", "es", "fr", "de", "pt-BR", "ko"):
            labels = set()
            for key in ["ui.why", "ui.why.calm", "ui.why.sleep", "ui.why.release", "ui.why.self", "ui.skip"]:
                self.assertIn(key, lines)
                labels.add(lines[key][lang].strip())
            self.assertNotIn("", labels)
            self.assertEqual(len(labels), 6)
        self.assertIn('onSkip: { finishWhy(skipped: true) }', VIEW)
        self.assertIn('_ in finishWhy(skipped: false)', VIEW)

    def test_first_work_and_only_why_wait_for_store_context(self):
        manager = (APP / "Services/AnalyticsManager.swift").read_text()
        self.assertIn('case firstWorkCompleted = "first_work_completed"', manager)
        launch = manager.split("private static func isLaunchMeasurement")[1].split("default:")[0]
        self.assertIn(".firstWorkCompleted", launch)
        # The question may opt in, but may not short-circuit other launch answers.
        self.assertNotIn('if event == .elderAnswer { return', launch)
        self.assertIn('if event == .elderAnswer, p["question"] as? String == "why" { return true }', launch)

    @unittest.skipUnless(shutil.which("swift"), "requires Swift")
    def test_one_arrival_no_answer_content_and_entitlement_rechecked(self):
        self.assertIn("func finishFirstMinute()", VIEW)
        phase = VIEW.split("private enum Phase", 1)[1].split("\n", 1)[0]
        handlers = VIEW.split("private func finishFirstMinute()", 1)[1].split("    private var onboardingBody", 1)[0]
        policy = (APP / "Onboarding/PaywallPackageSelection.swift").read_text().split("enum PaywallPresentationPolicy {")[1].split("\n}")[0]
        run = subprocess.run(["swift", "-"], text=True, capture_output=True, input="""
enum PaywallPresentationPolicy {
""" + policy + """
}
enum ChatView {
    static var entitled = false
    static func isEntitled() -> Bool { entitled }
}
enum V13Analytics {
    static var events: [String] = []
    static func answered(_ question: String, _ answer: String) { events.append(question + "." + answer) }
    static func firstWorkCompleted() { events.append("late") }
    static func onboardingPaywallArrived() { events.append("offer") }
}
class State {
    var offering = false
    var rooms = 0
    func advance() { rooms += 1 }
}
class Journey {
    let state = State()
    enum Phase""" + phase + """
    var phase = Phase.practicing
    func finishFirstMinute()""" + handlers.replace("private func", "func") + """
}
for skip in [false, true] {
    for subscribed in [false, true] {
        ChatView.entitled = false
        V13Analytics.events = []
        let journey = Journey()
        journey.finishFirstMinute()
        journey.finishFirstMinute()
        journey.resolveMembership(false)
        ChatView.entitled = subscribed
        journey.finishWhy(skipped: skip)
        journey.finishWhy(skipped: !skip)
        precondition(journey.state.rooms == (subscribed ? 1 : 0))
        precondition(journey.state.offering == !subscribed)
        precondition(V13Analytics.events == (subscribed ? [] : [skip ? "why.skipped" : "why.answered", "offer"]))
    }
}
for cached in [false, true] {
    ChatView.entitled = cached
    V13Analytics.events = []
    let subscriber = Journey()
    subscriber.finishFirstMinute()
    subscriber.resolveMembership(true)
    subscriber.finishWhy(skipped: false)
    precondition(subscriber.state.rooms == 1 && !subscriber.state.offering)
    precondition(V13Analytics.events.isEmpty)
}
""")
        self.assertEqual(run.returncode, 0, run.stderr)
