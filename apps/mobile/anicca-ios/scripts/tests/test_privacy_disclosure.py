"""The AI disclosure, the privacy manifest and the code must describe the same data."""
from pathlib import Path
import plistlib
import re
import unittest


ROOT = Path(__file__).resolve().parents[2]
APP = ROOT / "aniccaios"


class PrivacyDisclosureTests(unittest.TestCase):
    def test_what_is_sent_and_where_stays_visible_above_the_button(self):
        src = (APP / "V13/ConsentView.swift").read_text().split("struct ResearchConsentToggle")[0]
        folded = src[src.index("DisclosureGroup {"):src.index('.accessibilityIdentifier("v13-consent-details")')]
        visible = src.split('accessibilityIdentifier("v13-consent-agree")')[0].replace(folded, "")
        for text in ["AIと話す前に", "私たちのサーバー経由でAIの提供元に送ります", "あなたが書いたメッセージと直近の会話",
                     "目標・性格・睡眠・気分などの回答", "私たちのサーバーにも保存します", "名前・年齢・性別はAIに送りません"]:
            self.assertIn(text, visible)
            self.assertNotIn(text, folded)
        self.assertIn("同意後は、アニッチャから話しかけることがあります", folded)
        self.assertNotIn("エーアイ", src)

    def test_research_summary_is_visible_and_the_full_text_is_one_tap_away(self):
        src = (APP / "V13/ConsentView.swift").read_text().split("struct ResearchConsentToggle")[1]
        summary, detail = src.split("DisclosureGroup {", 1)
        self.assertIn("会話の本文・目標文・名前は含めません", summary)
        self.assertIn("ハッシュ", detail.split('"v13-research-details"')[0])

    def test_no_ad_attribution_sdk_or_device_id_forwarding(self):
        for path in [*APP.rglob("*.swift"), *APP.rglob("*.h"), ROOT / "aniccaios.xcodeproj/project.pbxproj",
                     ROOT / "aniccaios.xcodeproj/project.xcworkspace/xcshareddata/swiftpm/Package.resolved"]:
            text = path.read_text(encoding="utf-8")
            self.assertNotRegex(text, r"(?i)singular(sdk|manager|config|-ios-sdk|/singular)|import Singular", path.name)
            self.assertNotIn("collectDeviceIdentifiers", text, path.name)

    def test_manifest_declares_each_linked_type_and_no_tracking(self):
        manifest = plistlib.loads((APP / "PrivacyInfo.xcprivacy").read_bytes())
        self.assertIs(manifest["NSPrivacyTracking"], False)
        self.assertEqual(manifest["NSPrivacyTrackingDomains"], [])
        prefix = "NSPrivacyCollectedDataType"
        rows = {row[prefix].removeprefix(prefix): row for row in manifest["NSPrivacyCollectedDataTypes"]}
        self.assertEqual(set(rows), {
            "EmailAddress", "Name", "UserID", "DeviceID", "AudioData", "OtherUserContent", "Health",
            "PurchaseHistory", "ProductInteraction", "AdvertisingData", "CoarseLocation"})
        for name, row in rows.items():
            self.assertIs(row[prefix + "Linked"], True, name)
            self.assertIs(row[prefix + "Tracking"], False, name)
            self.assertTrue(row[prefix + "Purposes"], name)
        purposes = lambda name: {p.removeprefix(prefix + "Purpose") for p in rows[name][prefix + "Purposes"]}
        self.assertEqual(purposes("PurchaseHistory"), {"Analytics", "AppFunctionality"})
        self.assertIn("DeveloperAdvertising", purposes("AdvertisingData"))


if __name__ == "__main__":
    unittest.main()
