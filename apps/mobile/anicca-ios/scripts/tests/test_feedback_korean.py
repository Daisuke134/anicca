"""Korean feedback copy must explain how the note reaches the team."""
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
        self.assertIn("메모 작성 여부", SOURCE)
        self.assertIn("이메일을 보내야", SOURCE)
        self.assertIn("15분", SOURCE)


if __name__ == "__main__":
    unittest.main()
