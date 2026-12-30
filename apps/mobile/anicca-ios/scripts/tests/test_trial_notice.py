"""Exercise the trial reminder with a local notification center, without sending anything."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import unittest

APP = Path(__file__).resolve().parents[2] / "aniccaios"
SOURCE = (APP / "Onboarding/PaywallIntroSteps.swift").read_text()


class TrialNotice(unittest.TestCase):
    def test_preview_and_confirmation_in_every_language(self):
        rows = {r["id"]: r for r in json.loads((APP / "V13/Elder/elder-script.json").read_text())}
        preview, begun = SOURCE.split("struct PaywallBegunStepView")
        self.assertNotIn('"offer.remind"', preview)
        self.assertIn('words: ui("d.permission")', preview)
        self.assertIn('ElderVoice.shared.say("ui.d.permission")', preview)
        self.assertIn("told = await RenewalNotice.registered(for: trial.end)", begun)
        self.assertIn("detail: told", begun)
        self.assertIn(".task(id: scenePhase)", begun)
        self.assertIn("guard scenePhase == .active", begun)
        self.assertIn("await RenewalNotice.requestPermission()\n                next()", preview)
        self.assertIn("この日から、アプリを開いた時に聞く", begun)
        for lang, permission in [
            ("ja", "許可"), ("en", "allow"), ("es", "permites"), ("fr", "autorises"),
            ("de", "erlaubst"), ("pt-BR", "permitir"), ("ko", "허용"),
        ]:
            with self.subTest(lang=lang):
                self.assertIn(permission, rows["ui.d.permission"][lang].lower())
                for key in ("ui.d.remind", "ui.d.tell"):
                    self.assertNotRegex(rows[key][lang].lower(), "知らせ|will tell|tells you|avisar|avisa|prévien|bescheid|알려")

    @unittest.skipUnless(sys.platform == "darwin" and shutil.which("swift"), "needs Swift")
    def test_current_request_only(self):
        notice = SOURCE[SOURCE.index("enum RenewalNotice {"):].split("\n}", 1)[0] + "\n}"
        notice = notice.replace("UNUserNotificationCenter.current()", "centerStub")
        notice = notice.replace("UserDefaults.standard", "defaults").replace("= .standard", "= defaults")
        notice = notice.replace("500_000_000", "1_000_000")
        subprocess.run(["swift", "-"], input=STUB + "@MainActor " + notice + CHECKS, text=True, check=True)


STUB = """
import Foundation
import UserNotifications
let suite = UUID().uuidString
nonisolated(unsafe) let defaults = UserDefaults(suiteName: suite)!
defer { defaults.removePersistentDomain(forName: suite) }
final class NotificationScheduler {
    static let shared = NotificationScheduler()
    func requestAuthorizationIfNeeded() async -> Bool { false }
}
enum PaywallIntro { static var noticeDays = 2 }
enum AppConfig { static let revenueCatEntitlementId = "app" }
enum ReminderPlanner { static let bellSound = UNNotificationSound.default }
enum L10n { static func t(_ a: String, _ b: String, ko: String) -> String { b } }
enum ElderScript { static func notice(_ key: String) -> (text: String, id: Int)? { (key, 0) } }
enum Period { case trial }
struct Plan {
    let isActiveInCurrentEnvironment = true, willRenew = true, periodType = Period.trial
    var latestPurchaseDate: Date? = Date()
    let expirationDate: Date?
}
struct CustomerInfo { var entitlements: [String: Plan] }
enum UNAuthorizationStatus { case authorized, denied, notDetermined, provisional, ephemeral }
final class Center {
    var authorizationStatus = UNAuthorizationStatus.authorized
    var pending = [UNNotificationRequest]()
    var callbacks = [(Error?) -> Void]()
    func notificationSettings() async -> Center { self }
    func pendingNotificationRequests() async -> [UNNotificationRequest] { pending }
    func removePendingNotificationRequests(withIdentifiers ids: [String]) {}
    func add(_ request: UNNotificationRequest, withCompletionHandler callback: ((Error?) -> Void)? = nil) {
        pending = [request]
        if let callback { callbacks.append(callback) }
    }
}
let centerStub = Center()
"""

CHECKS = """
let end = Date().addingTimeInterval(7 * 86400)
let info = CustomerInfo(entitlements: ["app": Plan(expirationDate: end)])
func expect(_ expected: Bool, _ reason: String) async {
    let actual = await RenewalNotice.registered(for: end)
    if actual != expected { print(reason); exit(1) }
}
RenewalNotice.update(info)
await expect(false, "add not acknowledged")
let old = centerStub.pending
centerStub.callbacks[0](nil)
await expect(true, "accepted")
let other = await RenewalNotice.registered(for: end.addingTimeInterval(86400))
precondition(!other)
for status: UNAuthorizationStatus in [.denied, .notDetermined] {
    centerStub.authorizationStatus = status
    await expect(false, "permission missing")
}
centerStub.authorizationStatus = .authorized
RenewalNotice.update(info)
centerStub.callbacks[1](NSError(domain: "test", code: 1))
await expect(false, "failed add")
precondition(RenewalNotice.due(now: end.addingTimeInterval(-86400)) == true)
RenewalNotice.update(info)
centerStub.callbacks[2](nil)
let current = centerStub.pending
centerStub.pending = old
await expect(false, "same id and date, older request")
centerStub.pending = current
await expect(true, "current request")
centerStub.callbacks[1](NSError(domain: "test", code: 2))
await expect(true, "late callback for older request")
PaywallIntro.noticeDays = 3
await expect(false, "wrong day")
PaywallIntro.noticeDays = 2
centerStub.pending = []
await expect(false, "not pending")
centerStub.pending = current
RenewalNotice.update(CustomerInfo(entitlements: [:]))
await expect(false, "entitlement removed")
RenewalNotice.update(info)
centerStub.callbacks[3](nil)
await expect(true, "re-registered")
await RenewalNotice.requestPermission()
await expect(false, "permission request failed")
"""

if __name__ == "__main__":
    unittest.main()
