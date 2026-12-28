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
        later = PLANNER[PLANNER.index("    @MainActor static func answerBell("):PLANNER.index("        let minute = calendar.component(.hour, from: deliveredAt)")]
        batch = PLANNER.split("while let (count, permission) = requestedBatch {", 1)[1]
        cancel = batch[batch.index("            let expectedOwner"):batch.index("            let settings")]
        install = batch[batch.index("            let requests = planned"):batch.index("            let activeIDs")]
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
struct DailyWord {
    let id, theme, ref, ja, en, es, fr, de, ptBR: String
}
@MainActor final class UNUserNotificationCenter {
    static let center = UNUserNotificationCenter()
    static func current() -> UNUserNotificationCenter { center }
    var pending = Set(["unrelated"])
    var addDuringRead: (() async -> Void)?
    func pendingNotificationRequests() async -> [UNNotificationRequest] {
        let snapshot = pending.map { UNNotificationRequest(identifier: $0, trigger: nil) }
        let action = addDuringRead
        addDuringRead = nil
        await action?()
        return snapshot
    }
    var attemptedID = ""
    var duringAdd: () throws -> Void = {}
    func add(_ request: UNNotificationRequest) async throws {
        attemptedID = request.identifier
        try duringAdd()
        pending.insert(request.identifier)
    }
    func removePendingNotificationRequests(withIdentifiers ids: [String]) { pending.subtract(ids) }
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
""" + planner.replace("UserDefaults = .standard", "UserDefaults = store").replace(
            "UserDefaults.standard", "store") + """
    enum BellAction { case later }
    static func request(for fire: Date, calendar: Calendar, word: DailyWord) -> UNNotificationRequest {
        .init(identifier: "anicca-dm" + UUID().uuidString, trigger: UNCalendarNotificationTrigger(fire: fire))
    }
""" + later + """
    }
    @MainActor static func replaceWithEmptyPlan() async {
        let center = UNUserNotificationCenter.current()
        let planned = [(Date, UNNotificationRequest)]()
""" + cancel + """
        _ = revision
""" + install + """
    }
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
    ConsentStore.period = "second"
    precondition(!R.consumeChatReturn(evening))
    R.rememberChatReturn(evening, owner: "A")
    precondition(R.consumeChatReturn(evening))
}
@MainActor func tryLater(_ event: String, _ change: @escaping () throws -> Void) async {
    let center = UNUserNotificationCenter.current()
    let original = "anicca-dm" + UUID().uuidString
    DecisionRecorder.shared.owner = "A"
    R.setPaused(false)
    R.rememberChatReturn(original, owner: "A")
    center.duringAdd = change
    let ring = { await R.answerBell(.later, id: original, text: "bell", deliveredAt: Date()) }
    if event.hasPrefix("scan") {
        center.addDuringRead = ring
        await R.replaceWithEmptyPlan()
    } else {
        await ring()
    }
    if event == "after" || event == "scanStop" { R.setPaused(true) }
    DecisionRecorder.shared.owner = "A"
    let added = center.pending.subtracting(["unrelated"])
    if R.isPaused { R.setPaused(false) }
    let returns = R.consumeChatReturn(center.attemptedID)
    precondition(!R.consumeChatReturn(center.attemptedID))
    print(event, added.count, returns ? 1 : 0, center.pending.contains("unrelated"))
    center.pending = ["unrelated"]
}
await tryLater("pause") { R.setPaused(true) }
await tryLater("resume") { R.setPaused(true); R.setPaused(false) }
await tryLater("switch") { DecisionRecorder.shared.owner = "B" }
await tryLater("consent") { ConsentStore.period = "third" }
await tryLater("error") { throw CocoaError(.fileWriteUnknown) }
await tryLater("after") {}
await tryLater("normal") {}
await tryLater("scan") {}
await tryLater("scanStop") {}
"""
        with tempfile.TemporaryDirectory() as folder:
            script = Path(folder) / "main.swift"
            script.write_text(source)
            run = subprocess.run(["swift", str(script)], stdout=subprocess.PIPE, text=True, check=True)
            self.assertEqual(run.stdout.splitlines(), [
                "pause 0 0 true", "resume 0 0 true", "switch 0 0 true", "consent 0 0 true",
                "error 0 0 true", "after 0 0 true", "normal 1 1 true",
                "scan 1 1 true", "scanStop 0 0 true",
            ])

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
