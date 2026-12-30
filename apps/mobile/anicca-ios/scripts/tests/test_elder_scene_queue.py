"""Exercise the offline walk's receipt check without a device or credentials."""
import json
import runpy
import sqlite3
import unittest
from pathlib import Path


class ElderSceneQueue(unittest.TestCase):
    def test_sdk_queue_requires_the_complete_ordered_first_minute(self):
        check = runpy.run_path(str(Path(__file__).parents[1] / "check-offline-screens-scenes.py"))
        scenes = list(check["EXPECTED"])
        self.assertEqual(len(set(scenes)), 11)
        with sqlite3.connect(":memory:") as db:
            db.execute("CREATE TABLE mixpanel_REPLACEME_events(id INTEGER PRIMARY KEY, data BLOB)")
            for names, ok in [(scenes, True), (scenes[:-1], False), (scenes + scenes[:1], False),
                              (scenes[::-1], False), (scenes + ["first.unexpected"], False)]:
                db.execute("DELETE FROM mixpanel_REPLACEME_events")
                for name in names + ["room.home"]:
                    data = {"event": "elder_scene_viewed", "properties": {"flow": "v13", "scene": name}}
                    db.execute("INSERT INTO mixpanel_REPLACEME_events(data) VALUES (?)", (json.dumps(data).encode(),))
                self.assertEqual(check["read_scenes"](db) == scenes, ok)
