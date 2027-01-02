"""The AI disclosure, the privacy manifest and the code must describe the same data."""
from pathlib import Path
import json
import plistlib
import re
import unittest


ROOT = Path(__file__).resolve().parents[2]
APP = ROOT / "aniccaios"


class PrivacyDisclosureTests(unittest.TestCase):
    def test_no_ai_consent_screen_because_nothing_goes_to_an_ai(self):
        self.assertNotIn("AIConsentView", (APP / "V13/V13Root.swift").read_text())
        # Every sender still checks consent, and no screen grants it any more.
        granted = [path.name for path in APP.rglob("*.swift") if "ConsentStore.agree(" in path.read_text()]
        self.assertEqual(granted, [])

    def test_no_research_switch_and_no_new_research_uploads(self):
        screens = "".join(path.read_text() for path in APP.rglob("*.swift"))
        self.assertNotIn("v13-research-consent", screens)
        self.assertNotIn("pushReminder(", (APP / "AppDelegate.swift").read_text())
        # A withdrawal made offline in an older version must still reach the server.
        self.assertIn("DecisionRecorder.shared.flushSoon()", (APP / "V13/Elder/ElderRoomView.swift").read_text())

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
        self.assertEqual(len(rows), len(manifest["NSPrivacyCollectedDataTypes"]))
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
        # The answers people tap (worry, experience, place, number of precepts kept) go to analytics.
        for name in ("Health", "OtherUserContent"):
            self.assertIn("Analytics", purposes(name))

    def test_tapped_answers_are_collected_but_never_the_name_of_a_broken_precept(self):
        calls = "".join(path.read_text() for path in (APP / "V13/Elder").glob("*.swift"))
        self.assertEqual(sorted(re.findall(r'V13Analytics\.answered\("(\w+)"', calls)), ["drift", "heard", "level", "place", "precepts_kept", "sound", "taste", "worry"])
        self.assertIn('answered("precepts_kept", String(ElderPath.precepts.count - hard.count))', calls)
        descriptions = sorted((ROOT.parents[2] / "docs/app-store/1.13.0").glob("*.strings"))
        self.assertEqual([path.stem for path in descriptions], ["de-DE", "en-US", "es-ES", "fr-FR", "ja", "pt-BR"])
        for path in descriptions:
            self.assertNotRegex(path.read_text(), r"記録はこの端末に残ります|records stay on this device", path.name)

    def test_store_declaration_json_matches_privacy_manifest(self):
        manifest = plistlib.loads((APP / "PrivacyInfo.xcprivacy").read_bytes())
        store = json.loads((ROOT.parents[2] / "docs/app-store/1.13.0-privacy.json").read_text(encoding="utf-8"))
        prefix = "NSPrivacyCollectedDataType"
        categories = {
            "EmailAddress": "EMAIL_ADDRESS", "Name": "NAME", "UserID": "USER_ID", "DeviceID": "DEVICE_ID",
            "AudioData": "AUDIO", "OtherUserContent": "OTHER_USER_CONTENT", "Health": "HEALTH",
            "PurchaseHistory": "PURCHASE_HISTORY", "ProductInteraction": "PRODUCT_INTERACTION",
            "AdvertisingData": "ADVERTISING_DATA", "CoarseLocation": "COARSE_LOCATION",
        }
        purposes = {
            "Analytics": "ANALYTICS", "ProductPersonalization": "PRODUCT_PERSONALIZATION",
            "AppFunctionality": "APP_FUNCTIONALITY", "DeveloperAdvertising": "DEVELOPERS_ADVERTISING",
        }
        expected = {}
        for row in manifest["NSPrivacyCollectedDataTypes"]:
            category = categories[row[prefix].removeprefix(prefix)]
            expected[category] = [purposes[p.removeprefix(prefix + "Purpose")] for p in row[prefix + "Purposes"]]
        self.assertCountEqual([row["category"] for row in store["dataUsages"]], expected.keys())
        for usage in store["dataUsages"]:
            name = usage["category"]
            self.assertCountEqual(usage["purposes"], expected[name], name)
            # The manifest test above requires every category to be linked, with no tracking.
            self.assertEqual(usage["dataProtections"], ["DATA_LINKED_TO_YOU"], name)


    def test_store_declaration_json_matches_privacy_manifest(self):
        manifest = plistlib.loads((APP / "PrivacyInfo.xcprivacy").read_bytes())
        prefix = "NSPrivacyCollectedDataType"
        category_map = {
            "EmailAddress": "EMAIL_ADDRESS",
            "Name": "NAME",
            "UserID": "USER_ID",
            "DeviceID": "DEVICE_ID",
            "AudioData": "AUDIO",
            "OtherUserContent": "OTHER_USER_CONTENT",
            "Health": "HEALTH",
            "PurchaseHistory": "PURCHASE_HISTORY",
            "ProductInteraction": "PRODUCT_INTERACTION",
            "AdvertisingData": "ADVERTISING_DATA",
            "CoarseLocation": "COARSE_LOCATION",
        }
        purpose_map = {
            "Analytics": "ANALYTICS",
            "ProductPersonalization": "PRODUCT_PERSONALIZATION",
            "AppFunctionality": "APP_FUNCTIONALITY",
            "DeveloperAdvertising": "DEVELOPERS_ADVERTISING",
        }
        manifest_rows = {
            category_map[row[prefix].removeprefix(prefix)]: (
                {purpose_map[p.removeprefix(prefix + "Purpose")] for p in row[prefix + "Purposes"]},
                {"DATA_LINKED_TO_YOU"} if row[prefix + "Linked"] else {"DATA_NOT_LINKED_TO_YOU"},
            )
            for row in manifest["NSPrivacyCollectedDataTypes"]
        }
        decl = json.loads((ROOT.parents[2] / "docs/app-store/1.12.9-privacy.json").read_text(encoding="utf-8"))
        decl_rows = {
            row["category"]: (set(row["purposes"]), set(row["dataProtections"]))
            for row in decl["dataUsages"]
        }
        self.assertEqual(decl_rows, manifest_rows)

if __name__ == "__main__":
    unittest.main()
