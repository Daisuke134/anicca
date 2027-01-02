from pathlib import Path
import json
import plistlib
import unittest

ROOT = Path(__file__).resolve().parents[2]
REPO = ROOT.parents[2]

class PracticeSyncTests(unittest.TestCase):
    def read(self, name):
        return (ROOT / "aniccaios" / name).read_text(encoding="utf-8")

    def test_saved_and_erased_records_reach_sync(self):
        log = self.read("V13/MainTabsView.swift")
        self.assertIn('Notification.Name("v13.practice.syncRecorded")', log)
        self.assertIn('Notification.Name("v13.practice.syncErased")', log)
        self.assertIn("PracticeSync.shared", self.read("AppDelegate.swift"))
        sync = self.read("V13/PracticeSync.swift")
        self.assertIn("migrate(&state, owner: owner)", sync)
        self.assertIn("var training = false", sync)
        self.assertIn("pendingDeletions", sync)
        self.assertIn("PracticeSync.shared.start()", self.read("V13/V13Root.swift"))
        self.assertIn("PracticeSyncSettings()", self.read("V13/MenuSheet.swift"))

    def test_disclosure(self):
        log = self.read("V13/MainTabsView.swift")
        self.assertNotIn("Skip any item. Entries stay on this device.", log)
        self.assertIn("While server storage is on", log)
        manifest = plistlib.loads((ROOT / "aniccaios/PrivacyInfo.xcprivacy").read_bytes())
        types = [r["NSPrivacyCollectedDataType"] for r in manifest["NSPrivacyCollectedDataTypes"]]
        self.assertIn("NSPrivacyCollectedDataTypeSensitiveInfo", types)
        self.assertIn("While server storage is on", log)
        self.assertIn("Aniccaのサーバーに保存します", self.read("V13/PracticeSync.swift"))
        for lang in ("en", "ja"):
            path = REPO / ("products/anicca-products/apps/landing/app/privacy/" + lang + "/page.tsx")
            if path.exists():
                self.assertIn("PostgreSQL", path.read_text())

if __name__ == "__main__":
    unittest.main()
