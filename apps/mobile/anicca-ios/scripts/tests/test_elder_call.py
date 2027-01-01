"""A notification says which day it is, what is left and how long it takes. The server's old line is not received."""
import json
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parents[2] / "aniccaios"
LANGS = ("ja", "en", "es", "fr", "de", "pt-BR", "ko")


class ElderCall(unittest.TestCase):
    def test_every_title_is_short_and_says_what_to_do(self):
        lines = {x["id"]: x for x in json.loads((APP / "V13/Elder/elder-script.json").read_text(encoding="utf-8"))}
        for name in ("morning", "morning.day", "noon", "evening", "evening.day", "last", "away", "done"):
            for lang in LANGS:
                with self.subTest(name=name, lang=lang):
                    text = lines["ui.call." + name][lang]
                    self.assertLessEqual(len(text), 52)
                    self.assertEqual("{day}" in text, name.endswith(".day"))
                    if name != "done":
                        self.assertRegex(text, r"\d|\{day\}")

    def test_every_reminder_gets_a_title(self):
        code = (APP / "V13/OnboardingState.swift").read_text(encoding="utf-8")
        for title in ("ElderCall.title(on: fire", '"call.last"', '"call.away"'):
            self.assertIn(title, code)

    def test_the_old_server_line_is_not_received(self):
        self.assertIn("unregisterForRemoteNotifications", (APP / "AppDelegate.swift").read_text(encoding="utf-8"))
        self.assertIn("unregisterForRemoteNotifications", (APP / "Services/PushTokenService.swift").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
