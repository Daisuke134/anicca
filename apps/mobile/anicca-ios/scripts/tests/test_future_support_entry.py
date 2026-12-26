"""Native UI acceptance is separate; verify the real app entry and data boundary."""
from pathlib import Path
import unittest
import shutil
import subprocess

APP = Path(__file__).resolve().parents[2]
V13 = APP / "aniccaios" / "V13"


class FutureSupportEntryTests(unittest.TestCase):
    def test_future_tab_does_not_enter_legacy_editor(self):
        tabs = (V13 / "MainTabsView.swift").read_text()
        self.assertIn("docked(PracticeView(onOpenChat: { tab = 3 }).id(account.chatGeneration)).tag(2)", tabs)
        self.assertNotIn("FutureSimulationView().tag(2)", tabs)
        # A TabView that shrinks for the dock keeps the short height back home and swallows taps.
        self.assertNotIn("tab != 0", tabs)

    def test_reflection_renders_without_form_list_cells(self):
        source = (V13 / "MainTabsView.swift").read_text().split("struct PracticeView: View", 1)[1]
        self.assertNotIn("Form {", source)
        self.assertIn("ScrollView {", source)
        for control in ("v13-practice-date", "v13-practice-precept-", "v13-practice-open-chat"):
            self.assertIn(control, source)

    def test_meditation_presets_set_the_daily_total_without_removing_fine_control(self):
        tabs = (V13 / "MainTabsView.swift").read_text()
        practice = tabs.split("struct PracticeView: View", 1)[1]
        self.assertIn(r"meditationTotals(field(\.minutes))", practice)
        self.assertIn(r"field(\.minutes), maximum: 1440", practice)
        self.assertNotIn("Stepper(", practice)
        self.assertEqual(practice.count("PracticeCounter("), 3)  # kind acts, minutes, awareness
        counter = practice.split("struct PracticeCounter: View", 1)[1]
        for change in ("value = 0", "value = nil", "value = current + 1", "value = current - 1"):
            self.assertIn(change, counter)
        self.assertIn("current < maximum", counter)
        self.assertIn("current > 0", counter)
        self.assertIn("minutes.wrappedValue == nil", practice)
        self.assertIn("minutes.wrappedValue = total", practice)

    @unittest.skipUnless(shutil.which("swift"), "Swift toolchain unavailable")
    def test_daily_practice_is_optional_editable_and_private(self):
        tabs = (V13 / "MainTabsView.swift").read_text()
        store = tabs[tabs.index("struct PracticeLog {"):tabs.index("struct PracticeView: View")]
        probe = """
import Foundation
enum ChatClient { enum Owner { case guest(String), member(String) } }
enum DecisionRecordBuilder { static func sha256Hex(_ s: String) -> String { s } }
enum ElderMemory { static func erase(for owner: ChatClient.Owner?, defaults: UserDefaults) {} }
""" + store + """
let suite = UUID().uuidString
let defaults = UserDefaults(suiteName: suite)!
defer { defaults.removePersistentDomain(forName: suite) }
let g = UUID()
func open(_ owner: ChatClient.Owner?) -> PracticeLog? {
    PracticeLog(owner: owner, generation: g, defaults: defaults)
}
precondition(open(nil) == nil)
var a = open(.member("same"))!
var d = PracticeLog.Day()
precondition(d.minutes == nil && d.deeds == nil && d.precepts.isEmpty)
d.precepts = [0: true, 1: false, 2: true, 3: false, 4: true]
d.minutes = 0
d.deeds = 1
a.save(d, for: "2026-12-22", current: g)
var today = PracticeLog.Day()
today.minutes = 25
a.save(today, for: "2026-12-23", current: g)
var restored = open(.member("same"))!
precondition(restored.days["2026-12-22"] == d && restored.days["2026-12-23"] == today)
precondition(open(.guest("same"))!.days.isEmpty && open(.member("other"))!.days.isEmpty)
precondition(PracticeLog.minuteTotals == [0, 15, 30, 60])
for total in PracticeLog.minuteTotals {
    d.minutes = total
    restored.save(d, for: "2026-12-22", current: g)
    let saved = open(.member("same"))!.days
    precondition(saved["2026-12-22"] == d && saved["2026-12-23"] == today)
}
d.minutes = nil
restored.save(d, for: "2026-12-22", current: g)
precondition(open(.member("same"))!.days["2026-12-22"] == d)
d.precepts[1] = nil
d.minutes = 15
restored.save(d, for: "2026-12-22", current: g)
precondition(open(.member("same"))!.days["2026-12-22"] == d)
restored.save(.init(), for: "2026-12-22", current: g)
precondition(open(.member("same"))!.days.count == 1)
var guest = open(.guest("same"))!
guest.save(today, for: "2026-12-23", current: g)
PracticeLog.erase(for: .member("same"), defaults: defaults)
a.save(today, for: "2026-12-23", current: UUID())
precondition(open(.member("same"))!.days.isEmpty && open(.guest("same"))!.days.count == 1)
"""
        result = subprocess.run(["swift", "-"], input=probe, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr[:1000])

    def test_deletion_uses_the_owner_who_requested_it(self):
        app = (V13.parent / "AppState.swift").read_text().split("func signOutAndWipe()", 1)[1]
        self.assertLess(app.index("PracticeLog.erase(for: ChatClient.currentOwner())"), app.index("authStatus = .signedOut"))
        settings = (V13.parent / "Views/Feed/SettingsSheet.swift").read_text()
        switched = settings.split("guard AppState.shared.authStatus == original else {", 1)[1].split("return", 1)[0]
        self.assertIn("PracticeLog.erase(for: .member(credentials.userId))", switched)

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
