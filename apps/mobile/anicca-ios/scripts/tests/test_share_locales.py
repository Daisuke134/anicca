"""Source gate for the Share tab; locale screenshots still verify layout and glyphs."""
from pathlib import Path
import re
import unittest

V13 = Path(__file__).resolve().parents[2] / "aniccaios" / "V13"
LANGS = ("ko", "ja", "en", "es", "fr", "de", "ptBR")
STRINGS = re.compile(r'(\w+):\s*"((?:\\.|[^"\\])*)"')


class ShareLocaleTests(unittest.TestCase):
    def setUp(self):
        source = (V13 / "MainTabsView.swift").read_text()
        self.growth = source.split("struct GrowthView: View {", 1)[1]
        self.labels = [dict(STRINGS.findall(call)) for call in
                       re.findall(r"Text\(copy\.text\(UICopyIntent\.\w+, fallback: L10n\.t6\((.*?)\)\)", self.growth, re.DOTALL)]

    def test_every_share_copy_uses_the_six_locale_resolver(self):
        self.assertNotIn("L10n.t(", self.growth, "Bilingual resolver falls back to English")
        self.assertEqual(len(self.labels), 3, "Localize Share's title, subtitle, and share button")
        for label in self.labels:
            with self.subTest(english=label.get("en")):
                self.assertEqual(tuple(label), LANGS)
                self.assertTrue(all(value.strip() for value in label.values()))
                self.assertEqual(len(set(label.values())), 7,
                                 "Do not copy English fallback into another locale slot")

    def test_production_resolver_dispatches_to_the_reviewed_locale_slots(self):
        resolver = (V13 / "OnboardingConfig.swift").read_text().split("static func t6(", 1)[1]
        resolver = resolver.split("enum StepKind", 1)[0]
        for lang, arg in {"ja": "ja", "es": "es", "fr": "fr", "de": "de", "pt-BR": "ptBR"}.items():
            self.assertIn(f'case "{lang}": return {arg}', resolver)
        self.assertIn("default: return en", resolver)

    def test_share_button_keeps_its_real_destination_and_label_binding(self):
        self.assertIn('URL(string: "https://apps.apple.com/jp/app/id6755129214")', self.growth)
        self.assertRegex(self.growth, r"ShareLink\(item: storeURL\) \{\s*Text\(copy\.text\(UICopyIntent\.\w+, fallback: L10n\.t6\(")
        self.assertIn('.accessibilityIdentifier("v13-growth-share")', self.growth)


if __name__ == "__main__":
    unittest.main()
