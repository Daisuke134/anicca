"""Run the actual reminder routing code without scheduling an OS notification."""
from pathlib import Path
import subprocess
import tempfile
import unittest

APP = Path(__file__).resolve().parents[2] / "aniccaios"
PLANNER = (APP / "V13/OnboardingState.swift").read_text()


class ReminderChatReturn(unittest.TestCase):
    def test_personal_one_shot(self):
        planner = PLANNER[PLANNER.index("enum ReminderPlanner {"):PLANNER.index("    static func request(for fire:")]
        source = """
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
    static var agreed = true, period = "first"
    static func revision() -> String { period }
}
final class DecisionRecorder {
    static let shared = DecisionRecorder()
    var owner: String? = "A"
    func account() -> String? { owner }
}
""" + planner.replace("UserDefaults = .standard", "UserDefaults = store").replace(
            "UserDefaults.standard", "store").replace("UNUserNotificationCenter.current().removePendingNotificationRequests(withIdentifiers: activeIDs)", "") + """
    @MainActor static var activeRequests = [UNNotificationRequest]()
    static func scheduleNextDays() {}
}
let suite = UUID().uuidString
var store = UserDefaults(suiteName: suite)!
defer { store.removePersistentDomain(forName: suite) }
let morning = "anicca-dm" + UUID().uuidString
let evening = "anicca-de" + UUID().uuidString
typealias R = ReminderPlanner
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
    ConsentStore.agreed = false
    precondition(!R.consumeChatReturn(evening))
    ConsentStore.agreed = true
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

    def test_route(self):
        delegate = (APP / "AppDelegate.swift").read_text()
        tabs = (APP / "V13/MainTabsView.swift").read_text()
        self.assertIn("plan.save(for: owner)\n                rememberChatReturn(notification.identifier, owner: owner)", PLANNER)
        opened = delegate.split("if !isDismiss {", 1)[1].split("completionHandler()", 1)[0]
        self.assertIn("response.actionIdentifier == UNNotificationDefaultActionIdentifier", opened)
        self.assertIn("ReminderPlanner.consumeChatReturn", opened)
        self.assertLess(opened.index("ReminderPlanner.consumeChatReturn"), opened.index("ReminderPlanner.openedWord = alertBody"))
        self.assertLess(opened.index("ReminderPlanner.openedWord = alertBody"), opened.index("post(name: ReminderPlanner.openChat"))
        self.assertIn("QuoteNavigationCoordinator.shared.request", opened)
        self.assertIn(".onReceive(NotificationCenter.default.publisher(for: ReminderPlanner.openChat)) { _ in tab = 0 }", tabs)
