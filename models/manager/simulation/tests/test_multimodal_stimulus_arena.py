"""TDD tests for R-9 Bias-Aware Multimodal Stimulus Arena."""
import unittest

from models.manager.simulation.multimodal_stimulus_arena import (
    MultimodalStimulusSample,
    audit_multimodal_bias,
)


class MultimodalStimulusArenaTest(unittest.TestCase):
    def test_detects_downward_mean_shift_and_subgroup_flattening(self):
        biased_samples = [
            MultimodalStimulusSample('v1', 'video', 'night_anxious', human_score=4.5, sim_score=1.8),
            MultimodalStimulusSample('v2', 'video', 'night_anxious', human_score=4.3, sim_score=1.9),
            MultimodalStimulusSample('v3', 'video', 'morning_calm', human_score=2.5, sim_score=1.7),
            MultimodalStimulusSample('v4', 'video', 'morning_calm', human_score=2.7, sim_score=1.8),
        ]
        res = audit_multimodal_bias(biased_samples)
        self.assertTrue(res['downward_mean_shift_detected'])
        self.assertTrue(res['subgroup_flattening_detected'])
        self.assertFalse(res['passed_multimodal_guardrail'])
        self.assertLess(res['mae_after_calibration'], res['mae_before_calibration'])

    def test_passes_calibrated_multimodal_simulator(self):
        good_samples = [
            MultimodalStimulusSample('v1', 'ui_card', 'night_anxious', human_score=4.4, sim_score=4.3),
            MultimodalStimulusSample('v2', 'ui_card', 'morning_calm', human_score=2.1, sim_score=2.2),
        ]
        res = audit_multimodal_bias(good_samples)
        self.assertFalse(res['downward_mean_shift_detected'])
        self.assertFalse(res['subgroup_flattening_detected'])
        self.assertTrue(res['passed_multimodal_guardrail'])


if __name__ == '__main__':
    unittest.main()
