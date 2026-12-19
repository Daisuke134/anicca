"""Guard GB-309's real-flow selectors against purchase attempts and duplicate sends."""
from pathlib import Path
import unittest

FLOW = Path(__file__).resolve().parents[2] / "maestro/gb309/proof.yaml"


class GB309ProofSafetyTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = FLOW.read_text(encoding="utf-8")

    def test_plans_are_closed_by_identifier_without_touching_the_cta(self):
        paywall = self.source.split('id: "v13-paywall-real"', 1)[1].split('id: "v13-consent"', 1)[0]
        taps = [line for line in paywall.splitlines() if line.lstrip().startswith("- tapOn:")]
        self.assertEqual(taps, ['- tapOn: { id: "paywall-close-button", retryTapIfNoChange: false }'])
        self.assertIn('visible: { id: "paywall-close-button" }', paywall)
        self.assertNotIn('point:', paywall)

    def test_habit_signal_uses_exactly_one_nonretrying_native_send(self):
        chat = self.source.split("# 2. Send a real chat message", 1)[1].split("# 3. Menu:", 1)[0]
        sends = [line for line in chat.splitlines() if 'tapOn: { id: "v13-chat-send"' in line]
        self.assertEqual(sends, ['- tapOn: { id: "v13-chat-send", retryTapIfNoChange: false }'])
        self.assertNotIn("pressKey:", chat)
        self.assertIn('id: "v13-chat-reply"', chat)
