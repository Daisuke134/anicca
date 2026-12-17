import unittest

from models.manager.eval.rsi_change_contract import (
    CalibrationObservation,
    RsiChangeSpec,
    evaluate_rsi_change,
)


class RsiChangeContractTest(unittest.TestCase):
    def _make_calibrated_real_obs(self, n: int) -> list[CalibrationObservation]:
        return [
            CalibrationObservation(
                case_id=f"real-{i}",
                predicted_prob=0.8 if i % 2 == 0 else 0.2,
                real_outcome=1.0 if i % 2 == 0 else 0.0,
                is_synthetic=False,
                withdrawn=False,
                mature=True,
            )
            for i in range(n)
        ]

    def test_blocks_missing_baseline_or_rollback_and_synthetic_only(self) -> None:
        spec = RsiChangeSpec(
            speed="fast",
            candidate_ref="prompt-v2",
            baseline_ref="",
            rollback_target="prompt-v2",
        )
        synthetic = [
            CalibrationObservation(
                case_id="syn-1",
                predicted_prob=0.5,
                real_outcome=0.5,
                is_synthetic=True,
            )
        ]
        res = evaluate_rsi_change(spec, synthetic)
        self.assertFalse(res["allowed"])
        self.assertIn("missing_baseline_ref", res["blockers"])
        self.assertIn("rollback_equals_candidate", res["blockers"])
        self.assertIn("insufficient_real_n:0<1", res["blockers"])
        self.assertEqual(res["metrics"]["synthetic_excluded"], 1)

    def test_medium_loop_passes_with_50_calibrated_real_observations(self) -> None:
        obs = self._make_calibrated_real_obs(50)
        spec = RsiChangeSpec(
            speed="medium",
            candidate_ref="lora-v7",
            baseline_ref="lora-v6",
            rollback_target="lora-v6",
        )
        res = evaluate_rsi_change(spec, obs, max_brier=0.10, max_ece=0.25)
        self.assertTrue(res["allowed"], res["blockers"])
        self.assertEqual(res["metrics"]["real_n"], 50)
        self.assertAlmostEqual(res["metrics"]["brier"], 0.04, places=4)

    def test_slow_loop_requires_sealed_holdout_and_1000_real_cases(self) -> None:
        obs = self._make_calibrated_real_obs(100)
        spec = RsiChangeSpec(
            speed="slow",
            candidate_ref="m4-rc1",
            baseline_ref="m3-prod",
            rollback_target="m3-prod",
            sealed_holdout=False,
        )
        res = evaluate_rsi_change(spec, obs)
        self.assertFalse(res["allowed"])
        self.assertIn("slow_loop_requires_sealed_holdout", res["blockers"])
        self.assertIn("insufficient_real_n:100<1000", res["blockers"])


if __name__ == "__main__":
    unittest.main()
