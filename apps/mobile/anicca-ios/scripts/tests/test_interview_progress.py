"""The interview shows how many questions were answered, never an unmeasured score."""
from pathlib import Path
import unittest


V13 = Path(__file__).resolve().parents[2] / "aniccaios/V13"


class InterviewProgressTests(unittest.TestCase):
    def test_gauge_is_a_count_of_answered_questions(self):
        view = (V13 / "InterviewView.swift").read_text()
        self.assertIn("InterviewBank.answeredCount(state.answers)", view)
        self.assertIn(r"\(answered)/\(total)", view)

    def test_no_similarity_or_awakening_claim_on_any_v13_screen(self):
        for path in V13.glob("*.swift"):
            text = path.read_text()
            for claim in ["類似度", "imilarity", "覚醒", "Awakened"]:
                self.assertNotIn(claim, text, path.name)


if __name__ == "__main__":
    unittest.main()
