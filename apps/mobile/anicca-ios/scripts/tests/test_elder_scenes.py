"""The elder scenes count one screen name at a time and never send the words shown on it."""
import re
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parents[2] / "aniccaios"
MANAGER = (APP / "Services/AnalyticsManager.swift").read_text()
V13 = (APP / "V13/V13Analytics.swift").read_text()
FIRST = (APP / "V13/Elder/ElderFirstMinuteView.swift").read_text()
ROOM = (APP / "V13/Elder/ElderRoomView.swift").read_text()


class ElderScenes(unittest.TestCase):
    def test_event_carries_only_the_flow_and_scene_name(self):
        self.assertEqual(MANAGER.count('case elderScene = "elder_scene_viewed"'), 1)
        payload = V13.split("static func scene(_ name: String)")[1].split("\n    }")[0]
        self.assertIn('track(.elderScene, properties: ["flow": flow, "scene": name])', payload)
        self.assertEqual(set(re.findall(r'"(\w+)":', payload)), {"flow", "scene"})

    def test_first_minute_names_every_scene_without_its_answers(self):
        block = FIRST.split("private static func scene(_ moment: Moment) -> String {")[1].split("\n    }")[0]
        self.assertEqual(set(re.findall(r'"([a-z_.]+)"', block)), {
            "first.start", "first.hello", "first.drop", "first.worry", "first.worry_answer",
            "first.level", "first.level_answer", "first.heard", "first.promise",
        })
        self.assertIn('"first.breath\\(count)"', block)
        self.assertIn('case .answer(_, let after): return after == 0 ? "first.worry_answer" : "first.level_answer"', block)
        self.assertNotIn("ids", block)

    def test_first_minute_counts_once_even_if_the_group_appears_twice(self):
        appear = FIRST.split(".animation(.easeInOut(duration: AstryxTokens.duration.medium), value: moment)")[1]
        order = ["guard !counted else { return }", "counted = true", "V13Analytics.scene(Self.scene(moment))"]
        self.assertEqual([appear.index(part) for part in order], sorted(appear.index(part) for part in order))
        self.assertIn(".onChange(of: moment) { V13Analytics.scene(Self.scene($0)) }", appear)

    def test_room_names_only_shareable_stages_and_home(self):
        block = ROOM.split("private static func scene(_ act: Act?) -> String? {")[1].split("\n    }")[0]
        self.assertIn('guard let act else { return "room.home" }', block)
        self.assertEqual(set(re.findall(r'"([a-z_.]+)"', block)), {
            "room.home", "room.first", "room.back", "room.hundred", "room.vessels", "room.place", "room.ten",
            "room.stay", "room.joined", "room.path", "room.month", "room.times", "room.renew",
            "room.sermon", "room.sit.", "room.deed", "room.mirror", "room.jar",
            "room.learned", "room.taste", "room.taste_after",
            "room.stones", "room.passes", "room.week", "room.bedtime", "room.length",
            "room.last_breath", "room.day", "room.heard", "room.sermons", "room.long_talks",
        })
        self.assertIn('case .sermon, .told: return "room.sermon"', block)
        self.assertIn('case .sit(let plan), .tasteSit(let plan): return "room.sit." + plan.kind', block)
        self.assertNotIn("default:", block)
        self.assertNotIn("name", block)

    def test_private_reflection_and_support_are_not_scene_events(self):
        self.assertIn("case .relief, .hard: return nil", ROOM)
        self.assertNotIn('"room.relief"', ROOM)
        self.assertNotIn('"room.hard"', ROOM)

    def test_room_counts_home_on_appear_and_only_once_per_scene(self):
        self.assertIn(".onAppear {\n            arrive(scenePhase)\n            countScene()\n        }", ROOM)
        self.assertIn(".onChange(of: act) { _ in countScene() }", ROOM)
        helper = ROOM.split("private func countScene() {")[1].split("\n    }")[0]
        order = ["guard let name = Self.scene(act), name != lastScene else { return }", "lastScene = name", "V13Analytics.scene(name)"]
        self.assertEqual([helper.index(part) for part in order], sorted(helper.index(part) for part in order))
        self.assertIn("@State private var lastScene: String?", ROOM)


if __name__ == "__main__":
    unittest.main()
