"""App Store write-review link in the menu: official URL, 7 locales, wrapping, no incentive."""
import json
import re
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parents[2]
MENU = APP / "aniccaios/V13/MenuSheet.swift"
CHECKLIST = APP / "scripts/tests/elder-checklist.json"
EXPECTED_URL = "https://apps.apple.com/app/id6755129214?action=write-review"


class WriteReviewMenuTests(unittest.TestCase):
    def setUp(self):
        self.menu = MENU.read_text(encoding="utf-8")

    def _block(self) -> str:
        match = re.search(
            r'if let writeReview = URL\(string: "([^"]+)"\).*?\.accessibilityIdentifier\("v13-menu-write-review"\)',
            self.menu,
            re.S,
        )
        self.assertIsNotNone(match, "v13-menu-write-review block is missing from MenuSheet.swift")
        return match.group(0)

    def test_uses_official_write_review_url_and_wraps(self):
        block = self._block()
        self.assertIn(EXPECTED_URL, block)
        self.assertIn(".fixedSize(horizontal: false, vertical: true)", block)

    def test_has_all_seven_locales_without_incentive_or_rating_bias(self):
        block = self._block()
        for key in ("ko", "ja", "en", "es", "fr", "de", "ptBR"):
            m = re.search(rf'\b{key}:\s*"([^"]+)"', block)
            self.assertIsNotNone(m, f"Missing locale {key} in write-review row")
            label = m.group(1)
            self.assertGreater(len(label.strip()), 0)
            self.assertNotRegex(
                label,
                r"(?i)5[\s-]?star|five star|★|⭐|reward|gift|bonus|free|割引|特典|星5|高評価",
            )

    def test_registered_in_elder_checklist(self):
        items = json.loads(CHECKLIST.read_text(encoding="utf-8"))
        matches = [item for item in items if item.get("proof") == "v13-menu-write-review"]
        self.assertEqual(len(matches), 1)
        self.assertEqual(matches[0]["file"], "V13/MenuSheet.swift")
        self.assertEqual(matches[0]["picture"], "42-write-review")


if __name__ == "__main__":
    unittest.main()
