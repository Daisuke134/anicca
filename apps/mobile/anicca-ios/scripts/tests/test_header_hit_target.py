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
        self.assertEqual(flow.count('tapOn: { id: "elder-menu", retryTapIfNoChange: false }'), 2)  # settings, then plans
        after = flow.split('- tapOn: { id: "elder-menu"', 1)[1]
        self.assertIn('retryTapIfNoChange: false', after.split('\n', 1)[0])
        self.assertIn('v13-menu-goal', after.split('assertNotVisible:', 1)[1])
        for marker in ('v13-menu"', 'v13-menu-reminders"',
                       'v13-menu-close"', 'elder-main"', 'elder-words"'):
            self.assertIn(marker, after)
            after = after.split(marker, 1)[1]

    def test_menu_keeps_settings_without_habit_rows_or_refresh(self):
        menu = (ROOT / "aniccaios/V13/MenuSheet.swift").read_text()
        for marker in ("v13-menu-habit", "menuHabits", "state.habits", "fetchTwin("):
            self.assertNotIn(marker, menu)
        for marker in ("v13-menu-reminders", "UIApplication.openSettingsURLString", "v13-menu-pro",
                       "v13-menu-feedback", "v13-menu-twitch", "v13-menu-youtube", "v13-menu-close"):
            self.assertIn(marker, menu)

    def test_all_menu_flows_reject_empty_and_populated_habit_sections(self):
        for path in ("gate/03b-living-home-words-changed.yaml", "gate/05-settings-round-trip.yaml",
                     "gb309/proof.yaml", "v13-live-capture/capture.yaml"):
            with self.subTest(path=path):
                flow = (ROOT / "maestro" / path).read_text()
                self.assertIn('id: "v13-menu-reminders"', flow)
                for marker in ("habits", "habit-row", "habits-empty"):
                    self.assertIn('- assertNotVisible: { id: "v13-menu-' + marker + '" }', flow)
