"""The daily words themselves: tailored, sourced, in six languages, safe for a lock screen."""
from collections import Counter
import json
from pathlib import Path
import re
import unittest

APP = Path(__file__).resolve().parents[2]
V13 = APP / "aniccaios/V13"
LOCALES = ("ja", "en", "es", "fr", "de", "pt-BR")
THEMES = ("worry", "anger", "regret", "clinging", "lonely")


class DailyWords(unittest.TestCase):
    def setUp(self):
        self.words = json.loads((V13 / "daily-words.json").read_text())
        self.swift = (V13 / "DailyWords.swift").read_text()

    def test_enough_words_for_a_week_without_repeats(self):
        count = Counter(word["theme"] for word in self.words)
        # One themed word, a midday question or shared word, and an evening look back each day.
        self.assertEqual(count, {**{theme: 7 for theme in THEMES}, "common": 14, "aware": 7, "review": 7})
        self.assertEqual(len({word["id"] for word in self.words}), len(self.words))
        enum = self.swift.split("enum DailyWordTheme", 1)[1].split("var id:", 1)[0]
        for theme in THEMES:
            self.assertIn(theme, enum)
        # The person picks a worry. The other groups are chosen by the time of day.
        for group in ("aware", "review", "common"):
            self.assertNotIn(group, enum)
            self.assertIn(f'"{group}"', self.swift)

    def test_evening_words_cover_all_three_practices(self):
        evening = " ".join(word["ja"] for word in self.words if word["theme"] == "review")
        for practice in ("五戒", "善い", "瞑想"):
            self.assertIn(practice, evening)

    def test_every_word_is_complete_and_short_in_each_language(self):
        for locale in LOCALES:
            texts = [word[locale] for word in self.words]
            self.assertEqual(len(set(texts)), len(texts), locale)
            for word in self.words:
                with self.subTest(word=word["id"], locale=locale):
                    self.assertTrue(0 < len(word[locale]) <= (60 if locale == "ja" else 125))
                    if locale != "ja":
                        self.assertNotRegex(word[locale], r"[ぁ-んァ-ヶ一-龠]")

    def test_every_word_names_the_teaching_it_is_based_on(self):
        for word in self.words:
            self.assertRegex(word["ref"], r"^(Dhp|MN|SN|AN|DN|Snp|Iti) \d+(\.\d+)?$")
        for collection in {word["ref"].split()[0] for word in self.words}:
            self.assertIn(f'"{collection}": "', self.swift)

    def test_no_promise_pressure_or_claim_of_quoting(self):
        for word in self.words:
            with self.subTest(word=word["id"]):
                self.assertNotRegex(word["ja"], r"ブッダは言|必ず|絶対|治|しなければ|すべき|連続")
                self.assertNotRegex(word["en"], r"(?i)buddha said|guarantee|cure|must |streak|don't miss")

    def test_person_chooses_and_can_stop(self):
        menu = (V13 / "MenuSheet.swift").read_text()
        self.assertIn('accessibilityIdentifier("v13-menu-daily")', menu)
        self.assertIn('accessibilityIdentifier("v13-menu-proactive")', menu)
        save = self.swift.split("private func save() async", 1)[1].split("\n    }", 1)[0]
        self.assertLess(save.index("plan.save(for: owner)"), save.index("requestAuthorizationIfNeeded()"))
        self.assertLess(save.index("guard granted"), save.index("scheduleNextDays()"))

    def test_chat_never_asks_the_person_to_choose(self):
        chat = (V13 / "ChatView.swift").read_text()
        self.assertNotIn("DailyWordsInvite", chat + self.swift)
        self.assertNotIn("DailyWordsView", chat)


class CrisisHelp(unittest.TestCase):
    def test_help_is_on_device_and_never_behind_the_free_limit(self):
        chat = (V13 / "ChatView.swift").read_text()
        crisis = (V13 / "CrisisSupport.swift").read_text()
        self.assertNotRegex(crisis, r"URLSession|UserDefaults|Analytics")
        send = chat.split("private func send(editor:", 1)[1].split("private func submit(", 1)[0]
        self.assertLess(send.index("CrisisSupport.matches(text)"), send.index("quotaReached()"))
        self.assertIn("if !crisis { quotaCount() }", send)
        self.assertLess(send.index("crisisMessageID = turn.id"), send.index("submit(turn)"))
        for number in ("0120-279-338", "0120-061-338", '"988"', "116 123"):
            self.assertIn(number, crisis)


if __name__ == "__main__":
    unittest.main()
