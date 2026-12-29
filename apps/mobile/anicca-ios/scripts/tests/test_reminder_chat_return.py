"""Run the actual reminder routing code without scheduling an OS notification."""
from pathlib import Path
import subprocess
import tempfile
import unittest

APP = Path(__file__).resolve().parents[2] / "aniccaios"
PLANNER = (APP / "V13/OnboardingState.swift").read_text()


class ReminderChatReturn(unittest.TestCase):
    def planner_fixture(self):
        planner = PLANNER[PLANNER.index("enum ReminderPlanner {"):PLANNER.index("    static func request(for fire:")]
        return """
import Foundation
struct UNNotificationRequest {
    let identifier: String
    let trigger: Any?
}
struct UNCalendarNotificationTrigger {
    let fire: Date
    func nextTriggerDate() -> Date? { fire }
}
enum DailyWordPlan { static func defaults(count: Int) -> [Int] { [480] } }
enum DecisionRecordBuilder { static func sha256Hex(_ value: String) -> String { value } }
enum L10n {
    static func t6(ja: String, en: String, es: String, fr: String, de: String, ptBR: String) -> String { ja }
}
enum ConsentStore {
    static var period = "first"
    static func revision() -> String { period }
}
final class DecisionRecorder {
    static let shared = DecisionRecorder()
    var owner: String? = "A"
    func account() -> String? { owner }
}
struct DailyWord {
    var id, theme, ref, ja, en, es, fr, de, ptBR: String
    var ko: String?
}
@MainActor final class AppState {
    static let shared = AppState()
    var chatGeneration = UUID()
}
@MainActor final class UNUserNotificationCenter {
    static let main = UNUserNotificationCenter()
    static func current() -> UNUserNotificationCenter { main }
    var pending = Set<String>()
    var additions = 0
    var duringAdd: () throws -> Void = {}
    func add(_ request: UNNotificationRequest) async throws {
        try duringAdd()
        additions += 1
        pending.insert(request.identifier)
    }
    func removePendingNotificationRequests(withIdentifiers ids: [String]) {
        pending.subtract(ids)
    }
}
""" + planner.replace("UserDefaults = .standard", "UserDefaults = store").replace(
            "UserDefaults.standard", "store") + """
    @MainActor static var activeRequests = [UNNotificationRequest]()
    static func scheduleNextDays() {}
    // INSERT_LATER
}
let suite = UUID().uuidString
var store = UserDefaults(suiteName: suite)!
defer { store.removePersistentDomain(forName: suite) }
let morning = "anicca-dm" + UUID().uuidString
let evening = "anicca-de" + UUID().uuidString
typealias R = ReminderPlanner
"""

    def test_personal_one_shot(self):
        source = self.planner_fixture() + """
MainActor.assumeIsolated {
    R.rememberChatReturn(morning, owner: "A")
    R.rememberChatReturn(evening, owner: "A")
    for _ in 0..<20 {
        let cancelled = "anicca-dm" + UUID().uuidString
        R.rememberChatReturn(cancelled, owner: "A")
        let future = UNCalendarNotificationTrigger(fire: Date().addingTimeInterval(3600))
        let past = UNCalendarNotificationTrigger(fire: Date().addingTimeInterval(-60))
        R.forgetCancelled([.init(identifier: cancelled, trigger: future),
                           .init(identifier: morning, trigger: past),
                           .init(identifier: evening, trigger: future)], remaining: [evening], owner: "A")
        precondition(!R.consumeChatReturn(cancelled))
    }
    store = UserDefaults(suiteName: suite)!
    R.rememberChatReturn("anicca-daily-setting", owner: "A")
    precondition(!R.consumeChatReturn("anicca-daily-setting"))
    DecisionRecorder.shared.owner = "B"
    precondition(!R.consumeChatReturn(morning))
    DecisionRecorder.shared.owner = nil
    precondition(!R.consumeChatReturn(morning))
    DecisionRecorder.shared.owner = "A"
    precondition(!R.consumeChatReturn("anicca-dm" + UUID().uuidString))
    precondition(R.consumeChatReturn(morning))
    precondition(!R.consumeChatReturn(morning))
    precondition(R.consumeChatReturn(evening))
    R.rememberChatReturn(evening, owner: "A")
    R.setPaused(true)
    precondition(!R.consumeChatReturn(evening))
    R.setPaused(false)
    precondition(!R.consumeChatReturn(evening))
    R.rememberChatReturn(evening, owner: "A")
    ConsentStore.period = "second"
    precondition(!R.consumeChatReturn(evening))
    R.rememberChatReturn(evening, owner: "A")
    precondition(R.consumeChatReturn(evening))
}
"""
        with tempfile.TemporaryDirectory() as folder:
            script = Path(folder) / "main.swift"
            script.write_text(source)
            subprocess.run(["swift", str(script)], check=True)

    def test_later_during_and_after_add(self):
        branch = PLANNER[PLANNER.index("    @MainActor static func answerBell("):]
        later = branch[:branch.index("        let minute = calendar.component")] + "    }"
        source = self.planner_fixture().replace("// INSERT_LATER", """
    enum BellAction { case later, fewer }
    @MainActor static func skipNextAway() async {}
    static func request(for fire: Date, calendar: Calendar, word: DailyWord) -> UNNotificationRequest {
        precondition(abs(fire.timeIntervalSinceNow - 3600) < 10)
        return .init(identifier: evening, trigger: UNCalendarNotificationTrigger(fire: fire))
    }
""" + later) + """
@MainActor func run() async {
    let center = UNUserNotificationCenter.current()
    for step in ["pause", "resume", "account", "generation", "consent", "error", "normal"] {
        DecisionRecorder.shared.owner = "A"
        R.setPaused(false)
        R.rememberChatReturn(morning, owner: "A")
        center.duringAdd = {
            switch step {
            case "pause": R.setPaused(true)
            case "resume": R.setPaused(true); R.setPaused(false)
            case "account": DecisionRecorder.shared.owner = "B"
            case "generation": AppState.shared.chatGeneration = UUID()
            case "consent": ConsentStore.period = "replacement"
            case "error": throw CancellationError()
            default: break
            }
        }
        await R.answerBell(.later, id: morning, text: "test", deliveredAt: Date())
        DecisionRecorder.shared.owner = "A"
        if step == "normal" {
            let before = center.additions
            await R.answerBell(.later, id: morning, text: "test", deliveredAt: Date())
            if center.additions != before { print("duplicate action") }
            // A concurrent normal replan took its OS snapshot before this later action.
            R.activeRequests = []
        }
        let pending = center.pending.contains(evening)
        let valid = R.isMine(evening)
        if pending != (step == "normal") || valid != (step == "normal") {
            print("unexpected notification", step, pending, valid)
        }
        R.setPaused(true)
        if !center.pending.isEmpty { print("not removed on pause", step) }
        center.pending.removeAll()
    }
}
await run()
"""
        with tempfile.TemporaryDirectory() as folder:
            script = Path(folder) / "later.swift"
            script.write_text(source)
            result = subprocess.run(["swift", str(script)], capture_output=True, text=True, timeout=30)
            self.assertEqual(result.returncode, 0, result.stderr[:1600])
            self.assertEqual(result.stdout.strip(), "")

    def test_route(self):
        delegate = (APP / "AppDelegate.swift").read_text()
        room = (APP / "V13/Elder/ElderRoomView.swift").read_text()
        self.assertIn("plan.save(for: owner)\n                rememberChatReturn(notification.identifier, owner: owner)", PLANNER)
        opened = delegate.split("if !isDismiss {", 1)[1].split("completionHandler()", 1)[0]
        self.assertIn("response.actionIdentifier == UNNotificationDefaultActionIdentifier", opened)
        self.assertIn("ReminderPlanner.consumeChatReturn", opened)
        self.assertLess(opened.index("ReminderPlanner.consumeChatReturn"), opened.index("ReminderPlanner.openedWord = alertBody"))
        self.assertLess(opened.index("ReminderPlanner.openedWord = alertBody"), opened.index("post(name: ReminderPlanner.openChat"))
        self.assertIn("QuoteNavigationCoordinator.shared.request", opened)
        self.assertIn(".onReceive(NotificationCenter.default.publisher(for: ReminderPlanner.openChat)) { _ in readOpenedWord() }", room)

    def test_app_open_requires_a_valid_bell_return_or_quote_navigation(self):
        delegate = (APP / "AppDelegate.swift").read_text()
        callback = delegate.split("didReceive response: UNNotificationResponse", 1)[1].split("completionHandler()", 1)[0]
        event = "DecisionPointRecorder.shared.recordResponse(deliveryId: deliveryId, event: .appOpened)"
        before, routed = callback.split("ReminderPlanner.consumeChatReturn(id) {", 1)
        self.assertIn("NotificationEngagementTracker.captureOpened(", before)
        self.assertNotIn(event, before)
        if "var opens: Bool" in PLANNER:
            self.assertIn("self == .show || self == .back", PLANNER)
            self.assertIn("UNNotificationDefaultActionIdentifier || action?.opens == true", before)
        bell, quote = routed.split("} else {", 1)
        self.assertEqual(bell.count(event), 1)
        self.assertLess(bell.index(event), bell.index("post(name: ReminderPlanner.openChat"))
        self.assertEqual(quote.count(event), 1)
        self.assertIn("QuoteNavigationCoordinator.shared.request", quote)
