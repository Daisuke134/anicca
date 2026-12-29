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

    def test_recorder_still_honours_earlier_choices_and_withdrawals(self):
        src = CONSENT_VIEW.read_text(encoding="utf-8")
        self.assertNotIn("ResearchConsentToggle", src)
        self.assertNotIn("AIConsentView", src)
        self.assertIn("guard item.id == account.chatGeneration else { return }", src)
        self.assertIn("recorder.withdrawResearch(for: item.owner)", src)
        self.assertIn("recorder.withdrawGuestResearch(for: item.owner)", src)
        # Stored choices permit withdrawal only after upgrading.
        rec = RECORDER.read_text(encoding="utf-8")
        self.assertIn("var hasConsent: Bool { !withdrawalsOnly && current?.consent == true }", rec)
        self.assertIn("guard !withdrawalsOnly, let key = scope, state(key)?.consent == true", rec)
        self.assertIn("static let shared = DecisionRecorder(withdrawalsOnly: true)", rec)
        self.assertIn('record.event == "consent_revoked", record.surface == nil', rec)

    def test_maestro_gate_07_finds_only_the_elders_room(self):
        flow = GATE_07.read_text(encoding="utf-8")
        for gone in ("elder-talk", "v13-tab-0", "v13-menu-talk", "v13-menu-interview", "v13-menu-practice", "v13-menu-share"):
            self.assertIn(f'assertNotVisible: {{ id: "{gone}" }}', flow)
        self.assertIn('assertNotVisible: { id: "v13-research-consent" }', flow)


if __name__ == "__main__":
    unittest.main()
