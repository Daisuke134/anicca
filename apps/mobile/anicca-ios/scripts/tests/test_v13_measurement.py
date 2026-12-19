"""Check Swift event wiring against the live V13 entry point, offline."""
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parents[2] / "aniccaios"
MANAGER = (APP / "Services/AnalyticsManager.swift").read_text()
CHAT = (APP / "V13/ChatView.swift").read_text()
V13 = (APP / "V13/V13Analytics.swift").read_text()


class Measurement(unittest.TestCase):
    def test_validation_run_requires_valid_simulator_sha(self):
        import plistlib
        import subprocess
        info = plistlib.loads((APP / "Info.plist").read_bytes())
        self.assertEqual(info["AniccaValidationRun"], "$(ANICCA_VALIDATION_RUN)")
        self.assertLess(MANAGER.index('merged.removeValue(forKey: "validation_run")'),
                        MANAGER.index('merged.merge(context)'))
        source = MANAGER[MANAGER.index("    static func validationSHA"):MANAGER.index("    private var context:")]
        wiring = MANAGER[MANAGER.index("        if let sha = Self.validationSHA"):MANAGER.index("        return values", MANAGER.index("        if let sha = Self.validationSHA"))]
        wiring = wiring.replace('Bundle.main.object(forInfoDictionaryKey: "AniccaValidationSHA")', 'sourceSHA')
        wiring = wiring.replace('Bundle.main.object(forInfoDictionaryKey: "AniccaValidationRun")', 'run')
        probe = """import Foundation
        struct Probe {
        """ + source + """
        static func markers(_ environment: String, _ sourceSHA: String?, _ run: Any?) -> [String: String] {
            var values = [String: String]()
        """ + wiring + """
            return values
        }}
        let sha = String(repeating: "a", count: 40)
        precondition(Probe.markers("simulator", sha, "123.2") == ["validation_sha": sha, "validation_run": "123.2"])
        for bad in [nil, 12, "", "01.2", "1.0", "1.02", "0.1", "1.", ".2", "1.2.3", "１.2", "1.2\\n", "+1.2"] as [Any?] {
            precondition(Probe.markers("simulator", sha, bad) == ["validation_sha": sha])
        }
        for env in ["production", "sandbox"] { precondition(Probe.markers(env, sha, "1.2").isEmpty) }
        precondition(Probe.markers("simulator", "abc", "1.2").isEmpty)
        """
        subprocess.run(["swift", "-"], input=probe, text=True, check=True)

    def test_source_marker_is_owned_by_the_simulator_build(self):
        import plistlib
        info = plistlib.loads((APP / "Info.plist").read_bytes())
        self.assertEqual(info["AniccaValidationSHA"], "$(ANICCA_VALIDATION_SHA)")
        self.assertIn('Self.validationSHA(environment: environment, value: Bundle.main.object(forInfoDictionaryKey: "AniccaValidationSHA"))', MANAGER)
        self.assertIn('values["validation_sha"] = sha', MANAGER)
        self.assertLess(MANAGER.index('merged.removeValue(forKey: "validation_sha")'),
                        MANAGER.index('merged.merge(context)'))

    def test_only_marked_simulator_chat_completion_flushes_after_tracking(self):
        track = MANAGER.split("func track(_ event:", 1)[1].split("func trackScreenViewed", 1)[0]
        after = track.split("track(event: event.rawValue, properties: merged)", 1)[1]
        self.assertIn("""#if targetEnvironment(simulator)
        if event == .chatAttemptFinished, merged["validation_sha"] != nil {
            Mixpanel.mainInstance().flush()
        }
        #endif""", after)
        self.assertEqual(track.count(".flush()"), 1)

    def test_purchase_attempt_linkage(self):
        for view in ("PaywallVariantBView", "RetentionOfferSheet"):
            source = (APP / "Onboarding" / (view + ".swift")).read_text()
            self.assertEqual(source.count("let attemptID = UUID()"), 1)
            first = source.index("let attemptID = UUID()")
            start = source.index("trackPurchaseStarted(")
            self.assertLess(first, start)
            self.assertLess(start, source.index("Purchases.shared.purchase("))
            if view == "PaywallVariantBView":
                self.assertLess(first, source.index("trackPurchasePreflight("))
                self.assertLess(source.index("trackPurchasePreflight("), source.index("guard canPurchase else"))
            for method, count in (("trackPurchasePreflight", 2 if view == "PaywallVariantBView" else 0),
                                  ("trackPurchaseStarted", 1), ("trackPurchaseResult", 3), ("observePurchase", 1)):
                calls = source.split("AnalyticsManager.shared." + method + "(")[1:]
                self.assertEqual(len(calls), count)
                for call in calls:
                    self.assertIn("attemptID: attemptID", call.split(")", 1)[0])
        for method in ("trackPurchasePreflight", "trackPurchaseStarted", "trackPurchaseResult",
                       "observePurchase", "trackTrialStarted"):
            body = MANAGER.split("func " + method + "(", 1)[1].split("\n    }", 1)[0]
            self.assertIn('"purchase_attempt_id": attemptID.uuidString', body)
        self.assertIn('trackPurchaseResult("unverified"', MANAGER)
        self.assertIn('"has_trial": package.storeProduct.introductoryDiscount?.paymentMode == .freeTrial', MANAGER)

    def test_purchase_origin(self):
        self.assertIn('flowID: "v13-onboarding"', (APP / "V13/OnboardingView.swift").read_text())
        purchase = MANAGER.split('func observePurchase(')[1].split('func ')[0]
        self.assertIn('flowID == "v13-onboarding"', purchase)
        self.assertNotIn('v13-chat-gate', purchase)
        self.assertEqual(purchase.count('track(.onboardingPaywallPurchased,'), 1)
        self.assertIn('if isTrial { trackTrialStarted', purchase)
        self.assertIn('guard purchaseObservations.record(', purchase)

    def test_offering_and_steps(self):
        paywall = (APP / "Onboarding/PaywallVariantBView.swift").read_text()
        self.assertIn('"flow_id": flowID', paywall.split('track(.onboardingPaywallOfferingLoadResult,')[1].split(')')[0])
        screens = (APP / "Onboarding/OnboardingBibleViews.swift").read_text()
        for stage in ('entry', 'compare', 'reminder', 'plans'):
            self.assertEqual(screens.count('paywallStage(.' + stage + ','), 1)

    def test_explicit_exit_taps(self):
        screens = (APP / "Onboarding/OnboardingBibleViews.swift").read_text()
        self.assertIn('case paywallExitTapped = "paywall_exit_tapped"', MANAGER)
        self.assertIn('onFree: { exitPaywall(.free) }', screens)
        self.assertIn('Button(action: { exitPaywall(.close) })', screens)
        self.assertEqual(screens.count('exitPaywall(.'), 2)
        self.assertIn('onPurchaseSuccess: onPurchaseSuccess,', screens)
        self.assertIn('V13Analytics.paywallExit(action, stage: intro, flowID: flowID)\n        onDismiss()', screens)
        self.assertIn('guard flowID == "v13-onboarding" || flowID == "v13-chat-gate"', V13)
        self.assertIn('"flow_id": flowID, "stage": stage.rawValue, "action": action.rawValue', V13)
        for current, following in (("entry", "compare"), ("compare", "reminder"), ("reminder", "plans")):
            section = screens.split("where intro == ." + current + ":")[1].split(".onAppear")[0]
            self.assertIn("intro = ." + following, section)

    def test_destinations(self):
        tabs = (APP / 'V13/MainTabsView.swift').read_text()
        for idx, name in enumerate(['Chat', 'Interview', 'Future', 'Goals', 'Growth']):
            self.assertIn(f'case {idx}: screen = .v13{name}', V13)
            self.assertIn(f'.tag({idx})', tabs)
        self.assertIn('V13Analytics.tabViewed(tab)', tabs)
        self.assertIn('V13Analytics.tabViewed(selected)', tabs)
        for name in ['Voice', 'Menu', 'Interview']:
            self.assertIn(f'.analyticsScreen(.v13{name},', CHAT)
        self.assertIn('trackScreenViewedIfNeeded', V13)

    def test_attempts(self):
        body = CHAT.split("private func deliver(")[1].split("private func retryCard")[0]
        self.assertLess(body.index("outbox.begin(turn)"), body.index("V13Analytics.beginAttempt"))
        for outcome in ("silence", "reply", "failure", "unconfigured"):
            self.assertEqual(body.count(f'attempt.finish(.{outcome})'), 1)
        self.assertEqual(body.count('attempt.finish(.interrupted)'), 2)
        payload = V13.split("struct Attempt {")[1].split("static func chatOpened")[0]
        for unsafe in ["turn.text", "context", "draft", "recent_chat", "userId", "turn.replyTo"]:
            self.assertNotIn(unsafe, payload)
        self.assertIn('"attempt_id"', payload)
        self.assertIn('"turn_id"', payload)

    def test_first_observed_is_not_install(self):
        delegate = (APP / 'AppDelegate.swift').read_text()
        self.assertIn('V13Analytics.recordFirstObservedOpen()', delegate)
        self.assertIn('UserDefaults.standard', V13)
        self.assertIn('case firstObservedOpen = "first_observed_open"', MANAGER)
        self.assertNotIn('case firstObservedOpen = "install"', MANAGER)


if __name__ == "__main__":
    unittest.main()
