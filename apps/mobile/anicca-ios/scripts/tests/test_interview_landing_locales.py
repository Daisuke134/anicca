"""Verify Interview's real landing labels without touching the question/scoring bank."""
from pathlib import Path
import re
import unittest

V13 = Path(__file__).resolve().parents[2] / "aniccaios" / "V13"
LOCALES = ("ko", "ja", "en", "es", "fr", "de", "ptBR")
ARG = re.compile(r'(\w+):\s*"((?:\\.|[^"\\])*)"')


class InterviewLandingLocalesTests(unittest.TestCase):
    def setUp(self):
        view = (V13 / "MainTabsView.swift").read_text()
        self.landing = view.split("struct InterviewHomeView: View {", 1)[1].split("struct GrowthView: View {", 1)[0]
        self.labels = [dict(ARG.findall(call)) for call in
                       re.findall(r"Text\(copy\.text\(UICopyIntent\.\w+, fallback: L10n\.t6\((.*?)\)\)", self.landing, re.DOTALL)]

    def test_heading_description_and_start_have_six_locale_values(self):
        self.assertNotIn("L10n.t(", self.landing, "Interview landing should not fall back to English")
        self.assertEqual(len(self.labels), 3)
        for label in self.labels:
            with self.subTest(en=label.get("en")):
                self.assertEqual(tuple(label), LOCALES)
                self.assertTrue(all(value.strip() for value in label.values()))
                self.assertEqual(len(set(label.values())), 7)

    def test_landing_does_not_promise_more_than_real_session_length_or_verified_accuracy(self):
        bank = (V13 / "InterviewBank.swift").read_text()
        self.assertIn("static let sessionLength = 5", bank)
        self.assertIn(".prefix(sessionLength)", bank)
        self.assertIn("up to five questions", self.landing)
        self.assertNotIn("Every answer makes your twin more accurate", self.landing)

    def test_existing_start_button_still_launches_existing_interview(self):
        self.assertIn("Button { showInterview = true }", self.landing)
        self.assertIn('.accessibilityIdentifier("v13-ivtab-start")', self.landing)
        self.assertIn(".fullScreenCover(isPresented: $showInterview)", self.landing)
        self.assertIn("InterviewView()", self.landing)


if __name__ == "__main__":
    unittest.main()
