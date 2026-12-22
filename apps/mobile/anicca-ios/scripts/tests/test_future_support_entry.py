"""Native UI acceptance is separate; verify the real app entry and data boundary."""
from pathlib import Path
import unittest

APP = Path(__file__).resolve().parents[2]
V13 = APP / "aniccaios" / "V13"


class FutureSupportEntryTests(unittest.TestCase):
    def test_future_tab_does_not_enter_legacy_editor(self):
        tabs = (V13 / "MainTabsView.swift").read_text()
        self.assertIn("FutureSupportView(onOpenChat: { tab = 0 }).tag(2)", tabs)
        self.assertNotIn("FutureSimulationView().tag(2)", tabs)

    def test_new_future_entry_has_immediate_guidance_without_input_or_network(self):
        route = (V13 / "FutureSupportView.swift")
        self.assertTrue(route.exists(), "Future should have a form-free product entry point")
        source = route.read_text()
        self.assertIn('accessibilityIdentifier("v13-future-guided-support")', source)
        self.assertIn("Button(action: onOpenChat)", source)
        for forbidden in ("TextField(", "TextEditor(", ".task", "fetchTwin(", "URLSession", "LifePreview.request", "@EnvironmentObject"):
            self.assertNotIn(forbidden, source)

    def test_future_only_uses_current_scope_verified_saved_context(self):
        route = (V13 / "FutureSupportView.swift")
        self.assertTrue(route.exists(), "A real Future entry should use the consented adapter, never onboarding defaults")
        source = route.read_text()
        self.assertIn("if hasAIConsent, let context = saved.currentValue", source)
        self.assertIn("saved.updateAccess(to: saved.captureScope())", source)
        self.assertNotIn("state.habits", source)
        self.assertIn('accessibilityIdentifier("v13-future-saved-context")', source)

    def test_native_context_tests_are_compiled_into_the_unit_test_target(self):
        project = (APP / "aniccaios.xcodeproj/project.pbxproj").read_text()
        phase = project.split("CE3412D75D285B05E66EF9EB /* Sources */ = {", 1)[1].split("runOnlyForDeploymentPostprocessing", 1)[0]
        self.assertIn("FutureSavedContextTests.swift in Sources", phase)


if __name__ == "__main__":
    unittest.main()
