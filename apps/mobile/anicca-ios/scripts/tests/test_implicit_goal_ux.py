"""Regression contract tests for §19.1 Implicit-Goal Low-Friction iOS UX."""

from pathlib import Path
import unittest


MAIN_TABS = (
    Path(__file__).resolve().parents[2] / "aniccaios" / "V13" / "MainTabsView.swift"
)


class ImplicitGoalUXTests(unittest.TestCase):
    def setUp(self) -> None:
        self.src = MAIN_TABS.read_text(encoding="utf-8")

    def test_removes_forced_two_chore_checklist_defaults(self) -> None:
        self.assertNotIn("布団から出る", self.src)
        self.assertNotIn("Get out of bed", self.src)
        self.assertNotIn("水を飲む", self.src)
        self.assertNotIn("Drink water", self.src)

    def test_presents_calm_implicit_goal_note_and_single_optional_step(self) -> None:
        self.assertIn("v13-implicit-goal-note", self.src)
        self.assertIn("ひと息つく", self.src)
        self.assertIn("Take one breath", self.src)

    def test_preserves_maestro_gate_accessibility_contracts(self) -> None:
        self.assertIn('accessibilityIdentifier("v13-tab-\\(index)")', self.src)
        self.assertIn('accessibilityIdentifier("v13-goal-\\(i)")', self.src)
        self.assertIn('accessibilityIdentifier("v13-header-goals-pill")', self.src)
        self.assertIn('Today\'s goals \\(trailing)', self.src)


if __name__ == "__main__":
    unittest.main()
