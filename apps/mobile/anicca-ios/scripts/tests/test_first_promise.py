"""On day one the elder says when it comes back. It may not promise a bell the planner will hold back."""
import re
import unittest
from pathlib import Path

V13 = Path(__file__).resolve().parents[2] / "aniccaios/V13"


class FirstPromiseTests(unittest.TestCase):
    def test_promise_leaves_out_the_quiet_hour(self):
        view = (V13 / "Elder/ElderFirstMinuteView.swift").read_text(encoding="utf-8")
        planner = (V13 / "OnboardingState.swift").read_text(encoding="utf-8")
        margin = int(re.search(r"\$0 > minute \+ (\d+)", view).group(1))
        quiet = int(re.search(r"fire\.timeIntervalSince\(\$0\) < (\d+)", planner).group(1))
        self.assertGreaterEqual(margin * 60, quiet)


if __name__ == "__main__":
    unittest.main()
