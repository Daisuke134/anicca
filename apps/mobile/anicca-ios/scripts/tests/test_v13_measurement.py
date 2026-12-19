"""Check Swift event wiring against the live V13 entry point, offline."""
import re
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parents[2] / "aniccaios"
MANAGER = (APP / "Services/AnalyticsManager.swift").read_text()
CHAT = (APP / "V13/ChatView.swift").read_text()
V13 = (APP / "V13/V13Analytics.swift").read_text()


class Measurement(unittest.TestCase):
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

    def test_destinations(self):
        tabs = (APP / 'V13/MainTabsView.swift').read_text()
        self.assertEqual(re.findall(r'\.tag\((\d+)\)', tabs), ['0', '1', '2', '4'])
        self.assertEqual(re.findall(r'^\s*item\((\d+),', tabs, re.M), ['0', '1', '2', '4'])
        self.assertNotIn('DailyGoalsView()', tabs)
        self.assertIn('case 3: screen = .v13Goals', V13)  # Historical ID; do not recycle.
        for idx, name in ((0, 'Chat'), (1, 'Interview'), (2, 'Future'), (4, 'Growth')):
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
