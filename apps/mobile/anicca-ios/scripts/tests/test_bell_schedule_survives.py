"""The elder's bells must stay scheduled: an auth change or an unknown owner must not leave zero bells."""
from pathlib import Path
import re
import unittest

APP = Path(__file__).resolve().parents[2] / "aniccaios"


class BellScheduleSurvives(unittest.TestCase):
    def setUp(self):
        self.planner = (APP / "V13/OnboardingState.swift").read_text()
        self.delegate = (APP / "AppDelegate.swift").read_text()

    def test_auth_change_reschedules_instead_of_clearing(self):
        observer = self.planner.split("private static let observer", 1)[1].split(".sink", 1)[0]
        self.assertNotIn("map { _ in 0 }", observer)
        self.assertIn("authStatus.removeDuplicates().dropFirst()\n        .map { _ in windowDays }", observer)

    def test_unknown_owner_keeps_pending_bells(self):
        body = self.planner.split("private static func replace(days: Int)", 1)[1]
        guard = body.index("guard expectedOwner != nil else { continue }")
        removal = body.index("center.removePendingNotificationRequests(withIdentifiers: ours)")
        self.assertLess(guard, removal)

    def test_provisional_permission_still_gets_bells(self):
        self.assertIn("[.authorized, .provisional, .ephemeral].contains(settings.authorizationStatus)", self.planner)

    def test_foreground_reschedules_bells(self):
        active = self.delegate.split("func applicationDidBecomeActive", 1)[1].split("\n    }", 1)[0]
        self.assertIn("ReminderPlanner.scheduleNextDays()", active)


if __name__ == "__main__":
    unittest.main()
