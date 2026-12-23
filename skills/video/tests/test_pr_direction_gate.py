"""Deterministic unit tests for skills/video/pr_direction_gate.py."""
from __future__ import annotations

import copy
import json
import unittest
from pathlib import Path

from skills.video.pr_direction_gate import main, validate_pr_direction_spec

SPEC_PATH = Path(__file__).resolve().parents[1] / "specs" / "anicca_ios_pr_v1.json"


class TestPRDirectionGate(unittest.TestCase):
    def setUp(self) -> None:
        self.valid_spec = json.loads(SPEC_PATH.read_text(encoding="utf-8"))

    def test_canonical_anicca_ios_pr_spec_passes(self) -> None:
        self.assertEqual(validate_pr_direction_spec(self.valid_spec), [])
        self.assertEqual(main([str(SPEC_PATH)]), 0)

    def test_rejects_mock_capture_source(self) -> None:
        bad = copy.deepcopy(self.valid_spec)
        bad["scenes"][0]["capture_source"] = "mock_figma"
        errors = validate_pr_direction_spec(bad)
        self.assertTrue(any("real_ui" in e for e in errors), errors)

    def test_rejects_single_static_camera_angle(self) -> None:
        bad = copy.deepcopy(self.valid_spec)
        for s in bad["scenes"]:
            s["camera_angle"] = "front"
        errors = validate_pr_direction_spec(bad)
        self.assertTrue(any("angle variety" in e for e in errors), errors)

    def test_rejects_static_no_motion_scene_and_long_beat(self) -> None:
        bad = copy.deepcopy(self.valid_spec)
        bad["scenes"][1]["micro_motion"] = "none"
        bad["scenes"][1]["duration_s"] = 5.5
        errors = validate_pr_direction_spec(bad)
        self.assertTrue(any("micro_motion" in e for e in errors), errors)
        self.assertTrue(any("duration_s" in e for e in errors), errors)

    def test_rejects_consecutive_hard_cuts_and_unbridged_seamless(self) -> None:
        bad = copy.deepcopy(self.valid_spec)
        bad["scenes"][1]["transition_in"] = "hard_cut"
        bad["scenes"][2]["transition_in"] = "hard_cut"
        bad["scenes"][3]["carried_element"] = ""
        errors = validate_pr_direction_spec(bad)
        self.assertTrue(any("consecutive hard_cut" in e for e in errors), errors)
        self.assertTrue(any("carried_element" in e for e in errors), errors)

    def test_rejects_missing_swipe_reference_id(self) -> None:
        bad = copy.deepcopy(self.valid_spec)
        bad["reference_id"] = ""
        errors = validate_pr_direction_spec(bad)
        self.assertTrue(any("reference_id" in e for e in errors), errors)


if __name__ == "__main__":
    unittest.main()
