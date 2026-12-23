"""Source contract for the Interview exit path; native coverage is in Gate 08."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class InterviewExitTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = (ROOT / "aniccaios/V13/InterviewView.swift").read_text(encoding="utf-8")

    def test_active_question_has_an_immediate_exit_without_advancing(self):
        header = self.source.split("private var header: some View {", 1)[1].split("@ViewBuilder", 1)[0]
        match = re.search(r'Button\s*\{\s*dismiss\(\)\s*\}\s*label:\s*\{[\s\S]+?\.accessibilityIdentifier\("v13-iv-exit"\)', header)
        self.assertIsNotNone(match, "Interview needs an accessible direct dismiss action before any answer")
        self.assertIn(".frame(minWidth: 44, minHeight: 44)", match[0])
        self.assertNotIn(".disabled(", header)

    def test_completion_retains_its_existing_close_control(self):
        self.assertIn('.accessibilityIdentifier("v13-iv-close")', self.source)


if __name__ == "__main__":
    unittest.main()
