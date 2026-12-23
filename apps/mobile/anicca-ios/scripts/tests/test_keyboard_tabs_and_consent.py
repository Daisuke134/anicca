"""Regression checks for keyboard dismiss, all-tab Maestro E2E gate, and opt-in research consent."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
CHAT_VIEW = ROOT / "aniccaios" / "V13" / "ChatView.swift"
CONSENT_VIEW = ROOT / "aniccaios" / "V13" / "ConsentView.swift"
RECORDER = ROOT / "aniccaios" / "V13" / "DecisionRecorder.swift"
GATE_07 = ROOT / "maestro" / "gate" / "07-keyboard-dismiss-and-all-tabs.yaml"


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
        self.assertIn("@State private var researchOptIn = ResearchConsent.agreed", src)
        self.assertIn("ResearchConsentToggle(selection: $researchOptIn)", src)
        self.assertIn("if researchOptIn != ResearchConsent.agreed {", src)
        self.assertIn("ResearchConsent.set(researchOptIn)", src)
        # Disabling research consent in menu must continue working and queue withdrawals
        rec = RECORDER.read_text(encoding="utf-8")
        self.assertIn("var hasConsent: Bool { current?.consent == true }", rec)
        self.assertIn("guard let key = scope, state(key)?.consent == true", rec)
        self.assertIn("withdrawal", rec)

    def test_maestro_gate_07_covers_keyboard_dismiss_and_all_four_tabs(self):
        self.assertTrue(GATE_07.exists(), "Gate 07 Maestro flow must exist")
        flow = GATE_07.read_text(encoding="utf-8")
        for tab, destination in ((1, "v13-ivtab-start"), (2, "v13-practice-title"),
                                 (4, "v13-growth-share"), (0, "v13-chat-input")):
            after = flow.split(f'tapOn: {{ id: "v13-tab-{tab}"', 1)[1].split("- tapOn:", 1)[0]
            self.assertIn(f'visible: {{ id: "{destination}"', after)
        self.assertIn('assertVisible: { id: "v13-research-consent", checked: false }', flow)
        self.assertNotIn('tapOn: { id: "v13-growth-share"', flow)
        self.assertIn('assertNotVisible: { id: "v13-tab-3" }', flow)
        for marker in (
            "v13-chat-input",
            "v13-chat-dismiss-keyboard",
            "v13-tab-0",
            "v13-tab-1",
            "v13-tab-2",
            "v13-tab-4",
            "v13-ivtab-start",
            "v13-menu-button",
            "v13-research-consent",
        ):
            self.assertIn(marker, flow)


if __name__ == "__main__":
    unittest.main()
