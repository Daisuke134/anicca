"""The note reaches the team from the app itself, and the page never says so when it did not."""
from pathlib import Path
import re
import unittest

SOURCE = (Path(__file__).resolve().parents[2] / "aniccaios/V13/FeedbackInvite.swift").read_text()


class FeedbackKoreanTests(unittest.TestCase):
    def test_korean_feedback_and_email_draft(self):
        calls = re.split(r"L10n\.t6?\(", SOURCE)[1:]
        self.assertTrue(calls)
        for call in calls:
            with self.subTest(copy=call.strip()[:32]):
                self.assertRegex(call, r'ko:\s*"+[^"]*[가-힣]')

    def test_it_says_arrived_only_when_the_note_arrived(self):
        self.assertIn('appendingPathComponent("mobile/feedback")', SOURCE)
        self.assertIn("finish(arrived: await FeedbackInvite.send(text))", SOURCE)
        self.assertIn("메모는 아직 도착하지 않았어", SOURCE)
        # The server answers 202 when the mail to the team failed. Only 200 means a person can read it.
        self.assertIn("statusCode == 200", SOURCE)
        # Nothing is cut in silence, and the page stays until it can tell the truth.
        self.assertIn("prefix(FeedbackInvite.noteLimit)", SOURCE)
        self.assertIn(".interactiveDismissDisabled(sending)", SOURCE)
        # Nobody's id travels with the note.
        for word in ("appUserId", "deviceId", "distinctId"):
            self.assertNotIn(word, SOURCE)


if __name__ == "__main__":
    unittest.main()
