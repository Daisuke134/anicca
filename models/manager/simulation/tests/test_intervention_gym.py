"""TDD tests for T-D3b: Anicca Intervention RL Gym & CORO/GRPO advantage."""
import math
import unittest

from models.manager.simulation.intervention_gym import (
    AniccaInterventionGym,
    compute_coro_group_advantages,
)


class InterventionGymTest(unittest.TestCase):
    def test_determinism_and_no_send_advantage_when_fatigue_is_high(self):
        gym1 = AniccaInterventionGym()
        s1 = gym1.reset(seed=7, initial_fatigue=0.85, initial_rumination=0.40)
        _, r_send, _, info_send = gym1.step('breath_reset')

        gym2 = AniccaInterventionGym()
        s2 = gym2.reset(seed=7, initial_fatigue=0.85, initial_rumination=0.40)
        self.assertEqual(s1, s2)
        _, r_pass, _, info_pass = gym2.step('no_send')

        # When fatigue is high, no_send avoids spamming penalty and preserves trust
        self.assertGreater(r_pass, r_send)
        self.assertLess(info_pass['fatigue'], info_send['fatigue'])

    def test_coro_group_advantages_zero_mean_and_no_nan(self):
        adv = compute_coro_group_advantages([0.2, 0.8, 0.5, 0.5])
        self.assertEqual(len(adv), 4)
        self.assertAlmostEqual(sum(adv), 0.0, places=6)
        self.assertTrue(all(math.isfinite(x) for x in adv))

        flat = compute_coro_group_advantages([0.5, 0.5, 0.5])
        self.assertEqual(flat, [0.0, 0.0, 0.0])


if __name__ == '__main__':
    unittest.main()
