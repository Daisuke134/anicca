"""Source checks for the local, opt-in SwiftUI entry. Day rules run in Swift tests."""
from pathlib import Path
import unittest


class OnePracticeViewTests(unittest.TestCase):
    def test_stop_updates_current_and_other_open_windows(self):
        V13 = Path(__file__).resolve().parents[2] / "aniccaios/V13"
        screen = (V13 / "Elder/OnePracticeScreen.swift").read_text()
        store = (V13 / "Elder/OnePracticeStore.swift").read_text()
        self.assertIn(".onReceive(NotificationCenter.default.publisher(for: PracticeLog.onePracticeChanged))", screen)
        self.assertIn("private var displayedStop: Stop?", store)
        self.assertIn("displayedStop = stop", store)
        self.assertIn("displayedStop = pending", store)

    def test_local_review(self):
        path = Path(__file__).resolve().parents[2] / "aniccaios/V13/Elder/OnePracticeScreen.swift"
        self.assertTrue(path.exists(), "missing local review screen")
        view = path.read_text()
        self.assertIn("@ObservedObject private var account = AppState.shared", view)
        self.assertIn("switch store.state", view)
        for forbidden in ("Analytics", "URLSession", "ReminderPlanner", "NavigationStack", "NavigationLink"):
            self.assertNotIn(forbidden, view)
        self.assertNotIn("Goal.allCases", view)
        self.assertIn("case .ready(let goal):", view)
        self.assertIn("Text(Words.goal(goal))", view)
        self.assertIn("Button(Words.yes)", view)
        self.assertIn("Button(Words.notNow) { dismiss() }", view)
        self.assertEqual(view.count("store.start("), 1)
        self.assertIn("store.start(goal, now: Date())", view)
        self.assertEqual(view.count("AstryxButtonStyle(variant: .primary)"), 1)
        self.assertLess(view.index("goal == .alcohol"), view.index("Words.alcoholSafety"))
        self.assertLess(view.index("Words.alcoholSafety"), view.index("store.start("))
        self.assertLess(view.index("now < practice.updatedAt"), view.index("Words.clockChanged"))
        self.assertIn(".disabled(practice.paused && clockChanged)", view)
        self.assertLess(view.index("Words.consent"), view.index("store.start("))
        self.assertLess(view.index("questionDay(at:"), view.index("else if let day = practice.cueDay("))
        self.assertLess(view.index("interval.start"), view.index("Words.question("))
        self.assertLess(view.index("interval.end"), view.index("Words.question("))
        self.assertRegex(view, r"(?s)Words\.cue\(.*?\.onAppear\s*\{.*?markShown\(")
        self.assertIn("cueSaveFailed = true", view)
        self.assertIn(".alert(Words.cueSaveFailed, isPresented: $cueSaveFailed)", view)
        self.assertIn("answer(answer, id: practice.id, day: day, now: Date())", view)
        self.assertEqual(view.count("answerSaveFailed = !store.update"), 1)
        self.assertIn("answerSaveFailed = !store.update { $0.answer(", view)
        self.assertIn(".alert(Words.answerSaveFailed, isPresented: $answerSaveFailed)", view)
        words = path.with_name("OnePracticeWords.swift").read_text()
        warning = words.split("static var answerSaveFailed: String {")[1].split("}")[0]
        for language in ('L10n.lang == "ko"', "ja:", "en:", "es:", "fr:", "de:", "ptBR:"):
            self.assertIn(language, warning)
            self.assertIn(language, words.split("static var cueSaveFailed: String {")[1].split("}")[0])
        for label in ("pending", "pausedDays", "missing", "skipped"):
            self.assertIn(f"LabeledContent(Words.{label}, value: String(counts.{label}))", view)

    def test_stop_pending_hides_questions_and_allows_retry(self):
        elder = Path(__file__).resolve().parents[2] / "aniccaios/V13/Elder"
        view = (elder / "OnePracticeScreen.swift").read_text()
        words = (elder / "OnePracticeWords.swift").read_text()
        for kind, can_erase in (("pausePending", "true"), ("erasePending", "false")):
            branch = view.split(f"case .{kind}:")[1].split("case .", 1)[0].strip()
            self.assertEqual(branch, f"stopPending(Words.{kind}, canErase: {can_erase})")
        warning = view.split("private func stopPending(")[1].split("\n    }")[0]
        self.assertIn("Text(warning)", warning)
        self.assertIn("Text(Words.stopUntilRestart)", warning)
        self.assertIn("[stop = store.stopToRetry]", warning)
        self.assertIn("store.retryStop(confirmed: stop)", warning)
        self.assertIn("if canErase { eraseButton }", warning)
        for forbidden in ("practice.", "Words.question", "Words.cue", "response("):
            self.assertNotIn(forbidden, warning)
        for key in ("pausePending", "erasePending", "stopUntilRestart", "retryStop"):
            copy = words.split(f"static var {key}: String {{")[1].split("\n    }")[0]
            for language in ('L10n.lang == "ko"', "ja:", "en:", "es:", "fr:", "de:", "ptBR:"):
                self.assertIn(language, copy)
            self.assertNotIn(r"\(", copy)

    def test_confirmation_uses_only_the_presented_target(self):
        view = (Path(__file__).resolve().parents[2] / "aniccaios/V13/Elder/OnePracticeScreen.swift").read_text()
        self.assertIn("@State private var eraseTarget: OnePracticeStore.EraseTarget?", view)
        self.assertEqual(view.count("store.eraseTarget"), 1)
        self.assertLess(view.index("eraseTarget = store.eraseTarget"), view.index(".confirmationDialog("))
        self.assertIn("presenting: eraseTarget) { target in", view)
        self.assertIn("store.erase(confirmed: target)", view)
        self.assertNotIn("store.erase()", view)
        for trigger in ("account.chatGeneration", "phase"):
            change = view.split(f".onChange(of: {trigger})")[1].split("\n        }")[0]
            self.assertLess(change.index("eraseTarget = nil"), change.index("store.reload()"))
        self.assertIn(".onDisappear { eraseTarget = nil }", view)


if __name__ == "__main__":
    unittest.main()
