"""The chat header must not draw an edge under the status bar or cut the mascot."""
import re
import unittest
from pathlib import Path

CHAT = Path(__file__).resolve().parents[2] / "aniccaios/V13/ChatView.swift"

# Measured from the v13-happy / v13-sleepy / v13-blink art (1200 px square canvas):
# the drawn body is centered 82 px above the canvas center, and its farthest pixel is
# 0.453 of the canvas height from that body center.
BODY_SHIFT = 82 / 1200
BODY_RADIUS = 0.453
# MascotView: 4 degrees around the feet while waiting, 1.5 % breathing.
MOTION = 0.07 + 0.015


class ChatHeader(unittest.TestCase):
    def setUp(self):
        source = CHAT.read_text()
        self.header = source.split("private var header: some View {", 1)[1].split("// MARK: input", 1)[0]

    def test_header_has_no_band_of_its_own(self):
        self.assertNotIn("Rectangle().fill", self.header)
        self.assertNotIn("LinearGradient", self.header)
        self.assertNotIn(".white", self.header)

    def test_mascot_fits_inside_its_circle_in_both_sizes(self):
        heights = re.search(r"height: focused \? ([\d.]+) : ([\d.]+), mood", self.header).groups()
        circles = re.search(r"frame\(width: focused \? ([\d.]+) : ([\d.]+)", self.header).groups()
        shifts = re.search(r"offset\(y: focused \? ([\d.]+) : ([\d.]+)\)", self.header).groups()
        for height, circle, shift in zip(map(float, heights), map(float, circles), map(float, shifts)):
            off_center = abs(shift - BODY_SHIFT * height)
            self.assertLess(off_center, 0.5)
            self.assertLess((BODY_RADIUS + MOTION) * height + off_center, circle / 2)


if __name__ == "__main__":
    unittest.main()
