"""The elder speaks first: delivered words stay in the chat and practice answers stay on the phone."""
from pathlib import Path
import unittest

V13 = Path(__file__).resolve().parents[2] / "aniccaios/V13"


class PracticeToday(unittest.TestCase):
    def setUp(self):
        self.chat = (V13 / "ChatView.swift").read_text()
        self.card = (V13 / "PracticeToday.swift").read_text()

    def test_untapped_words_are_kept_before_the_notification_center_is_cleared(self):
        task = self.chat.split("            await collectDeliveredWords()\n", 1)[1]
        self.assertIn("ReminderPlanner.logDeliveredOnOpen", task)
        collect = self.chat.split("func collectDeliveredWords() async", 1)[1].split("\n    }\n", 1)[0]
        self.assertIn("!known.contains($0.id)", collect)
        self.assertIn("sentAt: word.date", collect)
        planner = (V13 / "OnboardingState.swift").read_text()
        delivered = planner.split("static func deliveredWords() async", 1)[1].split("\n    }\n", 1)[0]
        self.assertIn("isMine(", delivered)

    def test_tapped_word_is_not_written_twice(self):
        opened = self.chat.split("private func showOpenedWord()", 1)[1].split("\n    }\n", 1)[0]
        self.assertIn("messages.contains(where: { $0.id == id })", opened)
        self.assertIn("ReminderPlanner.openedID = id", (V13.parent / "AppDelegate.swift").read_text())

    def test_answers_never_become_messages_or_requests(self):
        self.assertNotRegex(self.card, r"URLSession|ChatClient|Analytics|UserDefaults")
        record = self.chat.split("private func recordPractice(", 1)[1].split("\n    }\n", 1)[0]
        self.assertNotRegex(record, r"messages|ChatMessage|submit|Analytics")

    def test_no_check_in_beside_a_crisis_message(self):
        self.assertIn("if let kind = practiceCheckIn, crisisMessageID == nil", self.chat)

    def test_no_shame_when_a_run_ends(self):
        self.assertNotRegex(self.card, r"途切れました|失敗|サボ|(?i:you lost|streak lost|you failed)")

    def test_every_text_has_six_languages(self):
        for call in self.card.split("L10n.t6(")[1:]:
            for name in ("ja:", "en:", "es:", "fr:", "de:", "ptBR:"):
                self.assertIn(name, call[:900])
        self.assertNotIn("L10n.t(", self.card)


if __name__ == "__main__":
    unittest.main()
