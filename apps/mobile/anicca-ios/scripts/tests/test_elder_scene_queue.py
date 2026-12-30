"""Exercise the offline walk's receipt check without a device or credentials."""
import json
import runpy
import sqlite3
import subprocess
import tempfile
import unittest
from pathlib import Path


class ElderSceneQueue(unittest.TestCase):
    def test_only_the_walk_copy_is_redirected(self):
        root = Path(__file__).parents[2]
        script = (root / "scripts/capture-offline-screens.sh").read_text()
        self.assertIn('-project "$work/source/aniccaios.xcodeproj"', script)
        setup = script.split("# Offline SDK setup", 1)[1].split("test_args=", 1)[0]
        with tempfile.TemporaryDirectory() as work:
            swift = Path("aniccaios/Services/AnalyticsManager.swift")
            original = (root / swift).read_text()
            local = Path(work) / "app"
            (local / swift).parent.mkdir(parents=True)
            (local / swift).write_text(original)
            result = subprocess.run(["bash", "-eu", "-c", 'work="$1"\n' + setup, "test", work], cwd=local)
            self.assertEqual(result.returncode, 0)
            self.assertEqual((local / swift).read_text(), original)
            copied = (Path(work) / "source" / swift).read_text()
            self.assertIn('flushInterval: 0, serverURL: "http://127.0.0.1:9"', copied)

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
