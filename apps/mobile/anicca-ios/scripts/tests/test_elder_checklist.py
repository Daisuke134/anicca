"""Everything in the approved interactive experience, checked against the app.

elder-checklist.json lists what the experience shows. `proof` is the code that does it and `picture` the screen of the
walk test that shows it. An entry without a file is not built yet, and has to be named here.
"""
import json
import runpy
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parents[2]
ITEMS = json.loads((APP / "scripts/tests/elder-checklist.json").read_text())
PICTURES = runpy.run_path(str(APP / "scripts/export-offline-screens.py"))["NAMES"]
NEXT_VERSION = ["心が離れる前に"]


class ElderChecklist(unittest.TestCase):
    def test_everything_in_the_experience_is_in_the_app(self):
        for item in ITEMS:
            with self.subTest(item["what"]):
                if item["scene"] not in NEXT_VERSION:
                    self.assertTrue(item["proof"])
                    self.assertIn(item["proof"], (APP / "aniccaios" / item["file"]).read_text())

    def test_every_picture_is_taken(self):
        for item in ITEMS:
            if item["picture"]:
                self.assertIn(item["picture"], PICTURES)


if __name__ == "__main__":
    unittest.main()
