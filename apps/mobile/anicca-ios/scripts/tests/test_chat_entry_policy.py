"""Source-only release invariants for plain chat, not native UI evidence."""
from pathlib import Path
import unittest

APP = Path(__file__).resolve().parents[2]


class ChatEntryPolicyTests(unittest.TestCase):
    def setUp(self):
        self.chat = (APP / "aniccaios/V13/ChatView.swift").read_text()
        self.config = (APP / "aniccaios/V13/OnboardingConfig.swift").read_text()
        self.ordinary_steps = self.config.split("static var steps:", 1)[1].split("static var diagnosticSteps:", 1)[0]
        self.send = self.chat.split("private func send(editor:", 1)[1].split("private func submit(", 1)[0]

    def test_standard_entry_has_one_welcome_not_intake_or_plans(self):
        self.assertIn("return [welcomeStep]", self.ordinary_steps)
        self.assertNotIn('key: "goal"', self.ordinary_steps)
        self.assertNotIn(".paywall(index:", self.ordinary_steps)

    def test_capped_typed_send_keeps_composer_and_does_not_open_plans(self):
        self.assertNotIn("showGate = true", self.send)
        self.assertIn("if quotaReached() { showQuotaNotice = true; return }", self.send)
        self.assertLess(self.send.index("if quotaReached()"), self.send.index('draft = ""'))
        self.assertIn('accessibilityIdentifier("v13-chat-limit")', self.chat)

    def test_typed_comedy_stays_in_one_chat_with_no_format_picker(self):
        self.assertNotIn('accessibilityIdentifier("v13-comedy")', self.chat)
        self.assertNotIn("requestComedy(", self.chat)
        self.assertIn('"intervention_channel": "chat"', self.send)


if __name__ == "__main__":
    unittest.main()
