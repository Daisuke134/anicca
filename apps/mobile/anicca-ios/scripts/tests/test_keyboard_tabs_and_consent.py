"""Regression checks for keyboard dismiss, all-tab Maestro E2E gate, and opt-in research consent."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
CHAT_VIEW = ROOT / "aniccaios" / "V13" / "ChatView.swift"
CONSENT_VIEW = ROOT / "aniccaios" / "V13" / "ConsentView.swift"
RECORDER = ROOT / "aniccaios" / "V13" / "DecisionRecorder.swift"
GATE_07 = ROOT / "maestro" / "gate" / "07-only-the-elders-room.yaml"


class KeyboardTabsAndConsentTest(unittest.TestCase):
    def test_chat_view_has_inline_keyboard_dismiss_and_resign_first_responder(self):
        src = CHAT_VIEW.read_text(encoding="utf-8")
        self.assertIn('accessibilityIdentifier("v13-chat-dismiss-keyboard")', src)
        self.assertIn("resignFirstResponder", src)
        self.assertIn("dismissKeyboard()", src)

    def test_inline_dismiss_does_not_cover_send(self):
        # Native JA reproduction 50519189589: secondary keyboard toolbar intercepted Send.
        src = CHAT_VIEW.read_text(encoding="utf-8")
        self.assertNotIn("ToolbarItemGroup(placement: .keyboard)", src)
        self.assertEqual(src.count('accessibilityIdentifier("v13-chat-dismiss-keyboard")'), 1)
        self.assertEqual(src.count('accessibilityIdentifier("v13-chat-send")'), 1)

    def test_consent_view_uses_saved_opt_in_and_supports_revocation(self):
        src = CONSENT_VIEW.read_text(encoding="utf-8")
        self.assertIn("struct ResearchConsentToggle: View", src)
        self.assertNotIn("AIConsentView", src)
        # Disabling research consent in menu must continue working and queue withdrawals
        rec = RECORDER.read_text(encoding="utf-8")
        self.assertIn("var hasConsent: Bool { current?.consent == true }", rec)
        self.assertIn("guard let key = scope, state(key)?.consent == true", rec)
        self.assertIn("withdrawal", rec)

    def test_maestro_gate_07_finds_only_the_elders_room(self):
        flow = GATE_07.read_text(encoding="utf-8")
        for gone in ("elder-talk", "v13-tab-0", "v13-menu-talk", "v13-menu-interview", "v13-menu-practice", "v13-menu-share"):
            self.assertIn(f'assertNotVisible: {{ id: "{gone}" }}', flow)
        self.assertIn('assertVisible: { id: "v13-research-consent", checked: false }', flow)


if __name__ == "__main__":
    unittest.main()
