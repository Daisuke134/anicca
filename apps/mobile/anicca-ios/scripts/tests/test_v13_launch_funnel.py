"""Exercise the app's launch queue with an in-memory Mixpanel sink."""
import shutil
import subprocess
import unittest
from pathlib import Path


class LaunchFunnel(unittest.TestCase):
    @unittest.skipUnless(shutil.which("swift"), "needs Swift")
    def test_store_resolution_keeps_v13_events_in_order_once(self):
        app = Path(__file__).resolve().parents[2] / "aniccaios"
        source = (app / "Services/AnalyticsManager.swift").read_text()
        events = source[source.index("enum AnalyticsEvent:"):source.index("enum AnalyticsScreenID:")]
        queue = source[source.index("    func track(_ event:"):source.index("    func trackScreenViewed(")]
        code = """
import Foundation
typealias MixpanelType = Any
enum V13Analytics { static let firstObservedOpenKey = "unused" }
class Mixpanel {
    static let sink = Mixpanel()
    static func mainInstance() -> Mixpanel { sink }
    var sent: [(String, [String: Any])] = []
    func track(event: String, properties: [String: Any]) { sent.append((event, properties)) }
}
""" + events + """
final class Manager {
    var context: [String: Any] = ["app_environment": "unknown"]
    var launchEvents: [(AnalyticsEvent, [String: Any])]? = []
""" + "\n".join(line for line in queue.splitlines() if "logger.debug(" not in line) + """
    func resolve(_ environment: String) {
        context = ["app_environment": environment, "ran_test_build": environment == "sandbox"]
        flushLaunchEvents()
    }
}
let sink = Mixpanel.sink
for environment in ["production", "sandbox", "unknown"] {
    let m = Manager()
    let answers: [AnalyticsEvent] = [.firstWorkCompleted, .elderAnswer, .elderAnswer, .notificationPermissionResult, .elderOffer]
    let payment: [AnalyticsEvent] = [.paywallShown, .onboardingPaywallOfferingLoadResult,
        .paywallDisclosureVisible, .productSelected, .purchaseRequested, .purchaseBlocked,
        .purchaseStarted, .purchaseResult, .onboardingPaywallPurchased, .trialStarted,
        .restoreStarted, .restoreResult]
    m.track(.firstWorkCompleted, properties: ["flow": "v13"])
    m.track(.elderAnswer, properties: ["flow": "v13", "question": "why", "answer": "skipped"])
    for event in answers.dropFirst(2) { m.track(event, properties: ["flow": "v13"]) }
    for event in payment { m.track(event, properties: ["flow_id": "v13-onboarding"]) }
    if !sink.sent.isEmpty { print("early", sink.sent.map { $0.0 }) }
    m.resolve(environment)
    m.resolve("production")
    if sink.sent.map({ $0.0 }) != (answers + payment).map({ $0.rawValue }) { print("order or count") }
    for (name, p) in sink.sent {
        if p["app_environment"] as? String != environment ||
           p["ran_test_build"] as? Bool != (environment == "sandbox") ||
           p["time"] == nil || p["time"] as? Int != p["event_timestamp"] as? Int { print(name) }
    }
    sink.sent.removeAll()
}
let m = Manager()
m.track(.purchaseResult, properties: ["flow_id": "legacy_paywall"])
for _ in 0..<33 { m.track(.purchaseRequested, properties: ["flow_id": "v13-elder"]) }
if sink.sent.map({ $0.0 }) != ["purchase_result", "purchase_requested"] { print("scope or cap") }
"""
        result = subprocess.run(["swift", "-"], input=code, text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "")
