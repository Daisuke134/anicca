"""Source guard for the plain header button. Device behavior is checked by Maestro."""
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class HeaderTarget(unittest.TestCase):
    def test_menu_label_includes_center_and_edges(self):
        view = (ROOT / "aniccaios/V13/ChatView.swift").read_text()
        button = view.split('private var header: some View', 1)[1].split(
            '.accessibilityIdentifier("v13-menu-button")', 1)[0]
        action, rest = button.split('} label: {', 1)
        self.assertIn('showMenu = true', action)
        label = rest.split('.accessibilityLabel', 1)[0].rsplit('}', 1)[0]
        frame = label.split('.frame(width: 44, height: 44)', 1)[1]
        self.assertIn('.contentShape(Rectangle())', frame)

    def test_settings_gate_requires_one_tap_and_real_editor(self):
        flow = (ROOT / "maestro/gate/05-settings-round-trip.yaml").read_text()
        self.assertEqual(flow.count('id: "v13-menu-button"'), 1)
        after = flow.split('id: "v13-menu-button"', 1)[1]
        self.assertIn('retryTapIfNoChange: false', after.split('- extendedWaitUntil:', 1)[0])
        self.assertIn('v13-menu-goal', after.split('assertNotVisible:', 1)[1])
        for marker in ('v13-menu"', 'v13-menu-habits"',
                       'v13-chat-input"', 'v13-chat-first-message"'):
            self.assertIn(marker, after)
            after = after.split(marker, 1)[1]
