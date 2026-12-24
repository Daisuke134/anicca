"""Regression probes for the two allowed push events and identity bridge."""
from pathlib import Path
import runpy
import unittest


class ProviderBoundary(unittest.TestCase):
    def test_rejects_extra_routes(self):
        contract = runpy.run_path(str(Path(__file__).with_name("test_analytics_provider_contract.py")))
        app = contract["APP"]
        swift = {p: p.read_text() for p in app.rglob("*.swift")}
        check = contract["check_notification_bridge"]
        check(swift)
        tracker = "Notifications/NotificationEngagementTracker.swift"
        identity = "Notifications/PostHogIdentity.swift"
        cases = [
            ("Services/PushTokenService.swift", "PostHogIdentity.recordServerProfileId", "discard"),
            ("AppDelegate.swift", "PostHogIdentity.distinctId", '"anonymous"'),
            ("AppDelegate.swift", "distinctId: postHogDistinctId,", 'distinctId: "anonymous",'),
            (tracker, "case .opened: return .notificationOpened", "case .opened: return .notificationReceived"),
            (tracker, "event: .opened,", "event: .received,"),
            (tracker, "AnalyticsManager.shared.track(event, properties: properties)", ""),
            (tracker, "https://us.i.posthog.com", "https://invalid.example"),
            (tracker, "host: defaultHost,", "host: otherHost,"),
            (tracker,'"event": event,','"event": "chat",'),
            (tracker,'event: event, distinctId: distinctId, properties: properties','event: "paywall", distinctId: distinctId, properties: properties'),
            ('Config.swift','','PostHogSDK.shared.capture("chat")'),
            (identity,'','PostHogSDK.shared.capture("chat")'),
            (tracker,'mixpanel(event.mixpanelEvent, mixpanelProperties(props))','// mixpanel(event.mixpanelEvent, mixpanelProperties(props))'),

            ('V13/V13Analytics.swift','','PostHogSDK.shared.capture("chat")'),
            ('Services/AnalyticsManager.swift','','let host = "https://us.i.posthog.com"'),
            ('AppDelegate.swift','','PostHogCaptureTransport.shared.capture(event: "paywall")'),
            ('Config.swift','','import PostHog'),
            ('Services/PushTokenService.swift','','transport.capture(event: "chat")'),
            (tracker,'case opened = "notification_opened"','case opened = "notification_opened", chat = "chat"'),
            (tracker,'event: event.rawValue','event: "chat"'),
            (tracker,'mixpanel(event.mixpanelEvent, mixpanelProperties(props))',''),
            (tracker,'transport.capture(event: event.rawValue','transport.capture(event: "chat", distinctId: personId, properties: props)\n        transport.capture(event: event.rawValue'),
            (identity,'event: "$identify"','event: "screen_viewed"'),
            (identity,'','import PostHog'),
        ]
        for name, old, new in cases:
            with self.subTest(path=name, change=new):
                path = app / name
                self.assertIn(old, swift[path])
                changed = swift[path].replace(old, new, 1) if old else swift[path] + "\n" + new
                with self.assertRaises(AssertionError):
                    check({**swift, path: changed})


if __name__ == "__main__":
    unittest.main()
