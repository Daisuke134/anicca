"""Source checks for the local, opt-in SwiftUI entry. Day rules run in Swift tests."""
from pathlib import Path
import unittest


class OnePracticeViewTests(unittest.TestCase):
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
        self.assertIn("answer(answer, id: practice.id, day: day, now: Date())", view)
        self.assertEqual(view.count("answerSaveFailed = !store.update"), 1)
        self.assertIn("answerSaveFailed = !store.update { $0.answer(", view)
        self.assertIn(".alert(Words.answerSaveFailed, isPresented: $answerSaveFailed)", view)
        words = path.with_name("OnePracticeWords.swift").read_text()
        warning = words.split("static var answerSaveFailed: String {")[1].split("}")[0]
        for language in ('L10n.lang == "ko"', "ja:", "en:", "es:", "fr:", "de:", "ptBR:"):
            self.assertIn(language, warning)
        self.assertLess(view.index(".confirmationDialog("), view.index("store.erase()"))
        for label in ("pending", "pausedDays", "missing", "skipped"):
            self.assertIn(f"LabeledContent(Words.{label}, value: String(counts.{label}))", view)


if __name__ == "__main__":
    unittest.main()
