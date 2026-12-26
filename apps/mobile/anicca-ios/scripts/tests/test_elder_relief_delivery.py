"""Exercise the launch-to-check-in contract without a store account."""
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parents[2] / "aniccaios"
ANALYTICS = (APP / "Services/AnalyticsManager.swift").read_text()
ROOM = (APP / "V13/Elder/ElderRoomView.swift").read_text()
VIEW = (APP / "V13/Elder/ElderReliefView.swift").read_text()


class ElderDelivery(unittest.TestCase):
    def test_wait_only_for_candidate_and_recheck_conditions_when_store_finishes(self):
        begin = ANALYTICS.split("func beginLaunchMeasurement()")[1].split("func resolveStoreEnvironment")[0]
        self.assertIn("checkingElderBuild = validationCandidate != nil", begin)
        resolve = ANALYTICS.split("func resolveStoreEnvironment()")[1].split("private static let testerAccount")[0]
        self.assertLess(resolve.index("defer"), resolve.index("AppTransaction.shared"))
        self.assertLess(resolve.index("checkingElderBuild = false"), resolve.index("post(name: Self.elderBuildResolved"))
        self.assertIn('verifiedStore == "sandbox"', ANALYTICS)
        self.assertIn("AnalyticsManager.elderBuildResolved", ROOM)
        ask = ROOM.split("private func askIfDue(")[1].split("private func arrive(")[0]
        self.assertLess(ask.index("checkingElderBuild"), ask.index("act = .relief"))
        self.assertIn("!RenewalNotice.scheduledToday()", ask)

    def test_foreground_uses_incoming_phase_before_claiming_a_visit(self):
        self.assertIn("if phase == .active { arrive(phase) }", ROOM)
        arrive = ROOM.split("private func arrive(_ phase: ScenePhase)")[1].split("struct ElderTracker")[0]
        self.assertIn("guard phase == .active", arrive)
        self.assertEqual(arrive.count("askIfDue(phase)"), 2)
        self.assertIn("private func askIfDue(_ phase: ScenePhase)", ROOM)
        self.assertIn("if $0 == .active { show($0) }", VIEW)
        self.assertIn("private func show(_ phase: ScenePhase)", VIEW)
        self.assertIn("guard phase == .active, !response.isClosed", VIEW)

    def test_no_extra_answer_fields_or_identity_drift(self):
        self.assertIn("ChatClient.currentOwner() == owner", VIEW)
        self.assertIn("AppState.shared.chatGeneration == generation", VIEW)
        self.assertIn("memory.firstDay == firstDay && memory.worry == worry", VIEW)
        self.assertIn("private var share = false", VIEW)
        submit = VIEW.split("private func submit(")[1]
        post = submit.index("V13Analytics.answered(question, answer.rawValue)")
        for guard in ["response.submit(answer)", "visit.current(ElderMemory.load", "response.shareable(optedIn: share"]:
            self.assertLess(submit.index(guard), post)
        self.assertNotIn(".track(", VIEW)
