"""Check the opt-in and disclosure boundaries of the settings form."""
from pathlib import Path
import re
import unittest

WORDS = (Path(__file__).resolve().parents[2] / "aniccaios/V13/DailyWords.swift").read_text()
PROMPT, SETTINGS = WORDS.split("struct DailyWordsView: View", 1)
SAVE = SETTINGS.split("private func save() async {")[1].split("\n    }", 1)[0]


class WeekSettings(unittest.TestCase):
    def test_daily_consent_is_not_weekly_consent(self):
        self.assertNotIn("weekConsent", PROMPT)
        self.assertIn("ElderMemory.setDelegation(allow, for: person)", PROMPT)
        self.assertIn("_weekly = State(initialValue: saved?.own == nil && memory.lots == true && memory.weekConsent != nil", SETTINGS)
        self.assertIn('["ja", "en", "es", "fr", "de", "pt-BR"].contains(L10n.lang)', SETTINGS)
        self.assertIn("if auto && lets && (weekSupported || memory.weekConsent != nil)", SETTINGS)
        self.assertIn(".disabled(!weekSupported && !weekly)", SETTINGS)
        self.assertIn("let wantsWeek = allow && weekly && (weekSupported || memory.weekConsent != nil)", SAVE)
        self.assertIn("ElderMemory.setDelegation(allow, for: person, weekly: wantsWeek, day: ElderRecord.dayKey())", SAVE)
        self.assertIn("!allow || savedTimes || withdrawingWeek", SAVE)
        self.assertLess(SAVE.index("memory = ElderMemory.load(for: person)"), SAVE.index("requestAuthorizationIfNeeded()"))

    def test_reopening_uses_separate_generations(self):
        self.assertNotIn("memory.weekConsent == memory.lotRevision", SETTINGS)
        self.assertNotIn("current.lotRevision == consent", SETTINGS)
        self.assertIn("current.weekConsent == consent, current.lotRevision == memory.lotRevision", SETTINGS)

    def test_privacy_and_comparison_are_localized(self):
        self.assertIn('accessibilityIdentifier("v13-weekly")', SETTINGS)
        week = SETTINGS.split("private var weekSettings: some View")[1]
        for company in ("OpenRouter", "Anthropic"):
            self.assertEqual(week.count(company), 7)
        for key in ("ko", "ja", "en", "es", "fr", "de", "ptBR"):
            self.assertEqual(len(re.findall(r'\b' + key + r': "', week)), week.count("L10n.t6("))
        for word in ("昨日までの7日", "時差", "気がかり", "善行", "五戒", "28日", "未測定"):
            self.assertIn(word, week)

    def test_show_only_saved_private_comparisons(self):
        self.assertIn("generation == account.chatGeneration", SETTINGS)
        self.assertIn("DisclosureGroup", SETTINGS)
        self.assertIn("try? JSONDecoder().decode(ElderWeekPractice.self, from: data)", SETTINGS)
        self.assertIn(".summary(at: Date())", SETTINGS)
        for source in ("device", "weekly"):
            self.assertIn(f"summary[.{source}]", SETTINGS)
        for metric in ("shown", "observing", "confirmed", "unknown", "sit", "walk", "deed", "precepts"):
            self.assertIn(f"count.{metric}", SETTINGS)
