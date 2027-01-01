"""A notification says which day it is, what is left and how long it takes. The server's old line is not received."""
import json
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parents[2] / "aniccaios"
LANGS = ("ja", "en", "es", "fr", "de", "pt-BR", "ko")


class ElderCall(unittest.TestCase):
    def test_every_title_is_short_and_says_what_to_do(self):
        lines = {x["id"]: x for x in json.loads((APP / "V13/Elder/elder-script.json").read_text(encoding="utf-8"))}
        for name in ("talk", "talk.day", "sit", "sit.day", "minute", "minute.day", "walk", "deed", "aware", "last", "away", "done"):
            for lang in LANGS:
                with self.subTest(name=name, lang=lang):
                    text = lines["ui.call." + name][lang]
                    self.assertLessEqual(len(text), 52)
                    self.assertEqual("{day}" in text, name.endswith(".day"))
                    if name != "done":
                        self.assertRegex(text, r"\d|\{day\}")

    def test_every_reminder_gets_a_title(self):
        code = (APP / "V13/OnboardingState.swift").read_text(encoding="utf-8")
        for title in ("ElderCall.title(work, on: fire", '"call.last"', '"call.away"'):
            self.assertIn(title, code)

    def test_a_press_starts_the_work_the_title_named(self):
        """Dais, 2027-01-01: the notification has to be the work that opens on the screen."""
        room = (APP / "V13/Elder/ElderRoomView.swift").read_text(encoding="utf-8")
        opened = room.split("private func readOpenedWord()", 1)[1].split("private func markMoneyDay", 1)[0]
        for work, starts in ((".walk", "start(walk)"), (".sit where record.today.minutes == 0", "start(plan())"),
                             (".minute where !record.progress.practice.doneToday", "sitOneMinute()")):
            line = opened.split(f"case {work}:", 1)[1].split("\n", 1)[0]
            self.assertIn(starts, line)
        self.assertIn("if sits { sitOneMinute() }", room)
        self.assertIn("minutes: 1, full: 1", room)
        delegate = (APP / "AppDelegate.swift").read_text(encoding="utf-8")
        self.assertLess(delegate.index("ReminderPlanner.openedWork = work"), delegate.index("post(name: ReminderPlanner.openChat"))

    def test_the_old_server_line_is_not_received(self):
        self.assertIn("unregisterForRemoteNotifications", (APP / "AppDelegate.swift").read_text(encoding="utf-8"))
        self.assertIn("unregisterForRemoteNotifications", (APP / "Services/PushTokenService.swift").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
