"""The long talks in the menu: every one has its voice, and its words follow the voice."""
import json
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parents[2]
ELDER = APP / "aniccaios/V13/Elder"
NAMES = ["walk", "gift", "lute", "bowl", "drop", "raft", "night"]


class ElderLongTalks(unittest.TestCase):
    def test_every_talk_has_a_voice_and_timed_words(self):
        for lang in ("ja", "en"):
            talks = json.loads((ELDER / f"long_talks_{lang}.json").read_text(encoding="utf-8"))
            self.assertEqual([talk["id"] for talk in talks], NAMES)
            for talk in talks:
                with self.subTest(lang=lang, talk=talk["id"]):
                    self.assertGreater((ELDER / f"Voice/long_{lang}_{talk['id']}.m4a").stat().st_size, 300_000)
                    times = [line["at"] for line in talk["lines"]]
                    self.assertEqual(times, sorted(times))
                    self.assertLess(times[-1], talk["seconds"])
                    self.assertTrue(talk["title"] and all(line["text"].strip() for line in talk["lines"]))

    def test_english_has_no_japanese(self):
        text = (ELDER / "long_talks_en.json").read_text(encoding="utf-8")
        self.assertNotRegex(text, r"[\u3040-\u30ff\u4e00-\u9fff]")

    def test_the_menu_opens_them_and_they_can_be_paused_and_ended(self):
        self.assertIn('onWork("long")', (APP / "aniccaios/V13/MenuSheet.swift").read_text(encoding="utf-8"))
        self.assertIn("ElderLongTalksView(onDone: finish)", (ELDER / "ElderRoomView.swift").read_text(encoding="utf-8"))
        view = (ELDER / "ElderLongTalks.swift").read_text(encoding="utf-8")
        for name in ("elder-long-pause", "elder-long-end", "elder-long-home"):
            self.assertIn(name, view)


if __name__ == "__main__":
    unittest.main()
