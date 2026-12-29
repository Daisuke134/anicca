"""Check the elder_practice event carries target completion and the local UTC offset."""

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2] / "aniccaios"
ANALYTICS = (ROOT / "V13/V13Analytics.swift").read_text()
RECORD = (ROOT / "V13/Elder/ElderRecord.swift").read_text()
PRACTICES = (ROOT / "V13/Elder/ElderPractices.swift").read_text()
WORKS = (ROOT / "V13/Elder/ElderWorks.swift").read_text()


def function_body(source: str, marker: str) -> str:
    start = source.index(marker)
    end = source.index("\n    }", start)
    return source[start:end]


class ElderPracticeMeasurementTest(unittest.TestCase):
    def test_every_practice_event_has_the_device_utc_offset(self):
        body = function_body(ANALYTICS, "static func practiced(")
        self.assertIn('"utc_offset_minutes": TimeZone.current.secondsFromGMT(for: Date()) / 60', body)
        self.assertIn("AnalyticsManager.shared.track(.elderPractice, properties: properties)", body)

    def test_target_completion_flag_is_only_on_sit_and_walk(self):
        self.assertIn("static func practiced(_ practice: Practice, by: String? = nil, early: Bool? = nil)", ANALYTICS)
        body = function_body(ANALYTICS, "static func practiced(")
        self.assertIn('if let early, practice == .sit || practice == .walk { properties["early"] = early }', body)
        self.assertIn('if let by { properties["by"] = by }', body)
        self.assertIn("early: Bool? = nil", RECORD)
        self.assertIn("V13Analytics.practiced(kind, early: early)", RECORD)

    def test_sit_view_records_whether_the_target_was_reached(self):
        self.assertIn("private func count(_ seconds: Int, early stoppedEarly: Bool)", PRACTICES)
        self.assertIn("early: stoppedEarly)", PRACTICES)
        stop = PRACTICES.split('Button(ui("stop"))', 1)[1].split('accessibilityIdentifier("elder-sit-stop")', 1)[0]
        self.assertIn("let stopped = !open || sitting.elapsed < 30", stop)
        self.assertIn("early = stopped", stop)
        self.assertIn("count(sitting.stop(), early: stopped)", stop)
        self.assertIn("count(Int(sitting.elapsed), early: false)", PRACTICES)
        disappear = PRACTICES.split(".onDisappear {", 1)[1].split("ElderVoice.shared.hush()", 1)[0]
        self.assertIn("let seconds = sitting.stop()", disappear)
        self.assertIn("early = !open || seconds < 30", disappear)
        self.assertIn("count(seconds, early: early)", disappear)

    def test_work_view_marks_fixed_time_stops_as_early_and_open_stops_as_reached(self):
        finish = function_body(WORKS, "private func finish(")
        self.assertIn(
            "ElderRecord.practised(walks ? .walk : .sit, seconds: seconds, minutes: minutes, as: plan.kind, start: start, early: !reachedEnd && !open)",
            finish,
        )


if __name__ == "__main__":
    unittest.main()
