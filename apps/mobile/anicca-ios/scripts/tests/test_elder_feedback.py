"""The room can ask once without stacking requests on a single day."""
from pathlib import Path
import shutil
import subprocess
import unittest

APP = Path(__file__).resolve().parents[2] / "aniccaios"
ROOM = (APP / "V13/Elder/ElderRoomView.swift").read_text()
FORM = (APP / "V13/FeedbackInvite.swift").read_text()
REVIEW = (APP / "Services/ReviewPromptCoordinator.swift").read_text()
POLICY = (APP / "Services/ReviewPromptPolicy.swift").read_text()


class ElderFeedbackTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("swift"), "Swift toolchain required")
    def test_real_days_and_lifetime_suppression_survive_reopening(self):
        policy = FORM[FORM.index("enum FeedbackInvite {"):FORM.index("struct V13FeedbackSheet")]
        program = """
import Foundation
enum L10n {
    static func t(_ ja: String, _ en: String, ko: String) -> String { en }
    static func t6(ko: String, ja: String, en: String, es: String, fr: String, de: String, ptBR: String) -> String { en }
}
""" + policy + POLICY + """
final class AppState {
    static let shared = AppState()
    func markReviewRequested() {}
}
struct AnalyticsManager {
    enum Event { case ratingStoreReviewRequested }
    static let shared = AnalyticsManager()
    func track(_ event: Event) {}
}
""" + REVIEW[REVIEW.index("final class ReviewPromptCoordinator"):REVIEW.index("    private func presentSystemReview")] + """
    private func presentSystemReview() { fatalError("Unexpected review") }
}
let name = "feedback-" + UUID().uuidString
let store = UserDefaults(suiteName: name)!
defer { store.removePersistentDomain(forName: name) }
func day(_ day: Int) -> Date {
    Calendar.current.date(from: DateComponents(year: 2026, month: 10, day: day, hour: 12))!
}
for d in [1, 1, 3, 3] {
    FeedbackInvite.recordActiveDay(day(d), defaults: store)
    precondition(!FeedbackInvite.shouldShowCard(defaults: store))
}
FeedbackInvite.recordActiveDay(day(6), defaults: store)
precondition(FeedbackInvite.shouldShowCard(defaults: store))
precondition(!FeedbackInvite.offered(on: day(6), defaults: store))
FeedbackInvite.markOffered(day(6), defaults: store)
FeedbackInvite.withdrawOffer(defaults: store)
precondition(!FeedbackInvite.offered(on: day(6), defaults: store))
precondition(FeedbackInvite.shouldShowCard(defaults: store))
FeedbackInvite.markOffered(day(6), defaults: store)
let reopened = UserDefaults(suiteName: name)!
precondition(FeedbackInvite.offered(on: day(6), defaults: reopened))
precondition(!FeedbackInvite.offered(on: day(7), defaults: reopened))
let reviews = ReviewPromptCoordinator(defaults: reopened)
for d in [1, 3, 6] { reviews.recordAppOpen(now: day(d)) }
precondition(!reviews.requestReviewIfAppropriate(now: day(6)) { fatalError("Same-day review") })
precondition(reviews.lastReviewRequestAt == nil)
precondition(reviews.requestReviewIfAppropriate(now: day(7)) {})
FeedbackInvite.recordActiveDay(day(7), defaults: reopened)
precondition(!FeedbackInvite.shouldShowCard(defaults: reopened))
"""
        result = subprocess.run(["swift", "-"], input=program, text=True, capture_output=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_priority_and_form_are_shared_with_the_menu(self):
        ask = ROOM.split("private func askIfDue(")[1].split("private func arrive(")[0]
        self.assertIn("if phase == .active { FeedbackInvite.recordActiveDay() }", ROOM)
        self.assertIn("!FeedbackInvite.offered()", ask)
        self.assertIn("!showBell", ask)
        self.assertIn("memory.hardDay != today", ask)
        self.assertIn("memory.relief?.moneyDay != today", ask)
        self.assertIn("memory.relief?.avoidsMoney(on: today) != true", ask)
        self.assertIn("lastReviewRequestAt", ask)
        self.assertLess(ask.index(".due("), ask.index("FeedbackInvite.shouldShowCard()"))
        self.assertIn('.sheet(isPresented: $showFeedback, onDismiss:', ROOM)
        self.assertIn('V13FeedbackSheet(surface: "elder", editing: $editingFeedback)', ROOM)
        self.assertIn("if showFeedback { FeedbackInvite.markOffered() }", ROOM)
        self.assertIn("!openedFromReminder", ask)
        opened = ROOM.split("private func readOpenedWord()")[1].split("private func markMoneyDay")[0]
        self.assertLess(opened.index("openedFromReminder = true"), opened.index("notice()"))
        for cleared in ("ReminderPlanner.openedWord = nil", "ReminderPlanner.openedAway = false", "ReminderPlanner.openedInUse = false"):
            self.assertLess(opened.index(cleared), opened.index("if editingFeedback"))
        self.assertLess(opened.index("deferredWord = (word, away, inUse, account.chatGeneration)"), opened.index("FeedbackInvite.withdrawOffer()"))
        self.assertIn("@State private var deferredWord:", ROOM)
        self.assertIn("guard pending.generation == account.chatGeneration else { return }", ROOM)
        self.assertIn("presentWord(pending.word, away: pending.away, inUse: pending.inUse)", ROOM)
        self.assertIn("sentiment != nil || !topics.isEmpty || !note.isEmpty", FORM)
        self.assertLess(ask.index("let owner = ChatClient.currentOwner()"), ask.index("else { return }"))
        self.assertIn('surface == "menu" ? L10n.t6', FORM)
        self.assertIn(" : V13MenuSheet.back", FORM)
