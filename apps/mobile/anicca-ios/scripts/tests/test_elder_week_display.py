"""Check the SwiftUI entry points without launching the app."""
from pathlib import Path
import unittest

ROOM = (Path(__file__).resolve().parents[2] / "aniccaios/V13/Elder/ElderRoomView.swift").read_text()


class ElderWeekDisplayTests(unittest.TestCase):
    def test_listen_freezes_one_choice_before_render(self):
        auto = ROOM.split("private var sermon: Act {")[1].split("private var lastSermon: Act")[0]
        self.assertIn('main(ui("listen")) { act = sermon }', ROOM)
        self.assertEqual(auto.count("ElderRecord.sermonContext(manual: false)"), 1)
        self.assertLess(auto.index("visit.context?.weeklyName"), auto.index("ElderPath.plannedSermon"))
        self.assertIn(".sermon(name, visit)", auto)
        self.assertIn(".told($0, visit)", auto)
        self.assertIn(".sermon(ElderPath.sermon(record.memory), visit)", auto)

    def test_replay_and_notification_keep_their_content(self):
        replay = ROOM.split("private var lastSermon: Act")[1].split("private var homeLine")[0]
        notification = ROOM.split("private func readOpenedWord()")[1].split("private func markMoneyDay")[0]
        for route in (replay, notification):
            self.assertIn("ElderRecord.sermonContext(manual: true)", route)
            self.assertNotIn("weeklyName", route)
        self.assertIn("memory.lastPlan.map { .told($0, visit) }", replay)
        self.assertIn("memory.lastSermon ?? ElderPath.sermon", replay)
        self.assertIn("ElderScript.notice(", notification)
        self.assertIn(".sermon(name,", notification)
        self.assertIn(".told(.shown, .init(context: nil))", ROOM)
        self.assertIn(".sermon(scene, .init(context: nil))", ROOM)

    def test_old_visits_cannot_be_completed_on_a_new_day_or_account(self):
        self.assertIn("owner == ChatClient.currentOwner()", ROOM)
        self.assertIn("generation == AppState.shared.chatGeneration", ROOM)
        self.assertIn("day == ElderRecord.dayKey()", ROOM)
        self.assertEqual(ROOM.count("self.act == act && visit.isCurrent()"), 2)
        view = ROOM.split("private struct SermonView: View")[1]
        self.assertLess(view.index("guard isCurrent()"), view.index("record.remember"))

    def test_only_current_visible_talk_records_once(self):
        view = ROOM.split("private struct SermonView: View")[1].split("private struct PlaceView")[0]
        self.assertEqual(ROOM.count(".id(visit.id)"), 2)
        self.assertEqual(ROOM.count("ElderRecord.showedSermon("), 1)
        self.assertNotIn("sermonContext(", view)
        display = view.split("carries: made == nil)")[1]
        self.assertIn(".task(id: visible)", display)
        self.assertIn("guard visible, !Task.isCancelled, isCurrent(), !lines.isEmpty, !showed", display)
        self.assertLess(display.index("showed = true"), display.index("ElderRecord.showedSermon(context)"))
        self.assertIn("scenePhase == .active && !showMenu && !showBell && !showPlans", ROOM)
