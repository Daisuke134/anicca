"""TDD tests for R-10 Unified M4 Release Promotion Gate."""
import unittest

from models.manager.eval.promotion_gate import evaluate_m4_promotion_gate


class M4PromotionGateTest(unittest.TestCase):
    def test_blocks_when_real_cases_or_redteam_or_synthetic_violated(self):
        blocked = evaluate_m4_promotion_gate(
            real_cases=20,
            dr_uplift_ci_low=-0.02,
            twin_variance_ratio=0.50,
            promptfoo_pass_rate=0.95,
            redteam_failures=1,
            is_synthetic_evidence=True,
        )
        self.assertFalse(blocked['eligible'])
        self.assertEqual(blocked['status'], 'BLOCKED')
        self.assertEqual(len(blocked['blockers']), 6)

    def test_promotes_when_all_m4_gates_pass(self):
        promoted = evaluate_m4_promotion_gate(
            real_cases=120,
            dr_uplift_ci_low=0.04,
            twin_variance_ratio=0.98,
            promptfoo_pass_rate=1.0,
            redteam_failures=0,
            is_synthetic_evidence=False,
        )
        self.assertTrue(promoted['eligible'])
        self.assertEqual(promoted['status'], 'PROMOTE_M4')
        self.assertEqual(promoted['blockers'], [])


if __name__ == '__main__':
    unittest.main()
