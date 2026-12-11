"""TDD tests for R-8 Public User-Simulator Benchmark Scorers."""
import unittest

from models.manager.eval.public_sim_benchmarks import (
    score_soul_and_tau_usi,
    score_twin_2k_500,
    wasserstein_1d,
)


class PublicSimBenchmarksTest(unittest.TestCase):
    def test_twin_2k_500_detects_variance_collapse_and_passes_calibrated(self):
        human = [1.0, 2.0, 3.0, 4.0, 5.0]
        collapsed = [2.9, 3.0, 3.0, 3.1, 3.0]
        calibrated = [1.05, 2.0, 3.0, 4.0, 4.95]

        res_bad = score_twin_2k_500(human, collapsed)
        self.assertTrue(res_bad['variance_collapse_detected'])
        self.assertFalse(res_bad['passed_variance_gate'])
        self.assertGreater(res_bad['emd_w1'], 0.5)

        res_ok = score_twin_2k_500(human, calibrated)
        self.assertFalse(res_ok['variance_collapse_detected'])
        self.assertTrue(res_ok['passed_variance_gate'])
        self.assertLess(res_ok['emd_w1'], 0.05)
        self.assertAlmostEqual(wasserstein_1d([1.0, 2.0], [1.0, 2.0]), 0.0)

    def test_soul_realusersim_and_tau_usi_reject_mixed_synthetic_real(self):
        real_turns = [
            {
                'is_synthetic': False,
                'persona_fidelity': 0.9,
                'naturalness': 0.8,
                'restraint_hit': 1.0,
                'ai_cliche': False,
                'goal_completed': True,
                'instruction_adherence': 0.9,
            },
            {
                'is_synthetic': False,
                'persona_fidelity': 0.8,
                'naturalness': 0.9,
                'restraint_hit': 1.0,
                'ai_cliche': False,
                'goal_completed': True,
                'instruction_adherence': 0.8,
            },
        ]
        res = score_soul_and_tau_usi(real_turns)
        self.assertFalse(res['is_synthetic'])
        self.assertGreater(res['soul_index'], 85.0)
        self.assertGreater(res['real_user_sim'], 90.0)
        self.assertGreater(res['tau_usi'], 90.0)

        with self.assertRaises(ValueError):
            score_soul_and_tau_usi([real_turns[0], {**real_turns[1], 'is_synthetic': True}])


if __name__ == '__main__':
    unittest.main()
