"""Source-only release invariants for plain chat, not native UI evidence."""
from pathlib import Path
import re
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

    def test_first_bubble_invites_practice_in_all_six_languages(self):
        greeting = self.chat.split("private var greeting: String {", 1)[1].split("private var headerHeight", 1)[0]
        for locale, ai, tradition, breath, letting_go in (
            ("ja", "AI", "テーラワーダ", "ひと呼吸", "手放"),
            ("en", "AI", "Theravada", "breath", "let go"),
            ("es", "IA", "theravada", "respir", "soltar"),
            ("fr", "IA", "theravāda", "respir", "lâcher"),
            ("de", "KI", "Theravada", "Atemzug", "loslassen"),
            ("ptBR", "IA", "theravada", "respir", "soltar"),
        ):
            with self.subTest(locale=locale):
                line = greeting.rsplit(f'{locale}: "', 1)[1].split('"', 1)[0]
                for word in (ai, tradition, breath, letting_go):
                    self.assertIn(word, line)

    def test_quick_replies_append_the_two_greeting_examples(self):
        replies = self.chat.split("private var quickReplies:", 1)[1].split("\n    }", 1)[0]
        greeting = self.chat.split("private var greeting:", 1)[1].split("\n    }", 1)[0]
        self.assertEqual(re.findall(r'L10n.t\("([^"]+)"', replies), ["いまから行ってくる", "あとでやる", "ちょっとつらい"])
        self.assertLess(replies.rfind("L10n.t("), replies.find("L10n.t6("))
        for locale in ("ja", "en", "es", "fr", "de", "ptBR"):
            with self.subTest(locale=locale):
                examples = re.findall(f'{locale}: "([^"]+)"', replies)
                self.assertEqual(len(set(examples)), 2)
                line = greeting.rsplit(f'{locale}: "', 1)[1].split('"', 1)[0]
                self.assertLess(line.index(examples[0]), line.index(examples[1]))

    def test_capped_typed_send_keeps_composer_and_does_not_open_plans(self):
        self.assertNotIn("showGate = true", self.send)
        self.assertIn("if quotaReached() { showQuotaNotice = true; return }", self.send)
        before, after = self.send.split("if outbox.consumeStop(text) {")
        stop, normal = after.split("}", 1)
        self.assertNotIn('draft = ""', before)
        self.assertEqual(" ".join(stop.split()), 'composerID = UUID() draft = "" return')
        self.assertLess(normal.index("if quotaReached()"), normal.index('draft = ""'))
        self.assertIn('accessibilityIdentifier("v13-chat-limit")', self.chat)

    def test_typed_comedy_stays_in_one_chat_with_no_format_picker(self):
        self.assertNotIn('accessibilityIdentifier("v13-comedy")', self.chat)
        self.assertNotIn("requestComedy(", self.chat)
        self.assertIn('"intervention_channel": "chat"', self.send)


if __name__ == "__main__":
    unittest.main()
