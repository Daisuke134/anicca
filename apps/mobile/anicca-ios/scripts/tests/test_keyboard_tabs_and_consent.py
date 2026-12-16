"""Regression checks for keyboard dismiss, all-tab Maestro E2E gate, and default-on research consent."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
CHAT_VIEW = ROOT / "aniccaios" / "V13" / "ChatView.swift"
CONSENT_VIEW = ROOT / "aniccaios" / "V13" / "ConsentView.swift"
GATE_07 = ROOT / "maestro" / "gate" / "07-keyboard-dismiss-and-all-tabs.yaml"


class KeyboardTabsAndConsentTest(unittest.TestCase):
    def test_chat_view_has_inline_keyboard_dismiss_and_resign_first_responder(self):
        src = CHAT_VIEW.read_text(encoding="utf-8")
        self.assertIn('accessibilityIdentifier("v13-chat-dismiss-keyboard")', src)
        self.assertIn("resignFirstResponder", src)
        self.assertIn("dismissKeyboard()", src)

    def test_consent_view_defaults_research_opt_in_true_and_commits_on_agree(self):
        src = CONSENT_VIEW.read_text(encoding="utf-8")
        self.assertIn("@State private var researchOptIn = true", src)
        self.assertIn("ResearchConsentToggle(selection: $researchOptIn)", src)
        self.assertIn("ResearchConsent.set(researchOptIn)", src)

    def test_maestro_gate_07_covers_keyboard_dismiss_and_all_five_tabs(self):
        self.assertTrue(GATE_07.exists(), "Gate 07 Maestro flow must exist")
        flow = GATE_07.read_text(encoding="utf-8")
        for marker in (
            "v13-chat-input",
            "v13-chat-dismiss-keyboard",
            "v13-tab-0",
            "v13-tab-1",
            "v13-tab-2",
            "v13-tab-3",
            "v13-tab-4",
            "v13-ivtab-start",
            "v13-goal-0",
            "v13-menu-button",
            "v13-research-consent",
        ):
            self.assertIn(marker, flow)


if __name__ == "__main__":
    unittest.main()
