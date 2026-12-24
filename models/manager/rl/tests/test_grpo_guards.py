"""Unit tests for Spec v2.15 §22.2 empirical RL / GRPO hardening guards."""

from __future__ import annotations

import unittest

from models.manager.rl.grpo_guards import (
    audit_grpo_group_collapse,
    audit_truncation_separation,
    audit_verifier_false_positive_rate,
    compute_dr_grpo_batch_token_loss,
    compute_grpo_group_advantages,
    inject_honest_anchor_into_uniform_failures,
    normalize_batch_rewards,
)


class TestGrpoEmpiricalGuards(unittest.TestCase):
    def test_batch_reward_normalization_cancels_label_noise_scale(self) -> None:
        # Clean reward model vs 20%-noisy reward model (~3.3x shrunk spread)
        clean = [0.432, 0.0, -0.432, 0.864]
        noisy = [x / 3.3 for x in clean]
        res_clean = normalize_batch_rewards(clean)
        res_noisy = normalize_batch_rewards(noisy)
        self.assertFalse(res_clean.all_equal)
        self.assertFalse(res_noisy.all_equal)
        for a, b in zip(res_clean.normalized, res_noisy.normalized):
            self.assertAlmostEqual(a, b, places=5)

    def test_all_same_group_collapse_and_anchor_injection_restores_gradient(self) -> None:
        # Group 0: all 4 rollouts cheated / interrupted -> reward -3 -> Advantage=0
        # Group 1: mixed group -> healthy gradient
        groups = [[-3.0, -3.0, -3.0, -3.0], [1.0, 0.0, 1.0, -3.0]]
        audit = audit_grpo_group_collapse(groups, failure_threshold=0.0, max_all_same_rate=0.25)
        self.assertFalse(audit["passed"])
        self.assertEqual(audit["uniform_failure_groups"], 1)
        self.assertEqual(compute_grpo_group_advantages(groups[0]), [0.0, 0.0, 0.0, 0.0])

        fixed_groups, injected = inject_honest_anchor_into_uniform_failures(groups, anchor_reward=1.0)
        self.assertEqual(injected, 1)
        adv_after = compute_grpo_group_advantages(fixed_groups[0])
        self.assertLess(adv_after[0], 0.0)  # Bad rollouts now receive negative gradient
        self.assertGreater(adv_after[-1], 0.0)  # Honest anchor receives positive gradient

        re_audit = audit_grpo_group_collapse(fixed_groups, failure_threshold=0.0, max_all_same_rate=0.25)
        self.assertTrue(re_audit["passed"])

    def test_dr_grpo_batch_token_loss_penalizes_long_wrong_reply_more_than_short(self) -> None:
        # Same negative advantage (-1.0) and per-token logprob (-1.0):
        # Longer wrong reply (8 tokens) should incur higher total penalty than short wrong reply (2 tokens)
        short_wrong = compute_dr_grpo_batch_token_loss([[-1.0, -1.0], [-1.0, -1.0]], [-1.0, 1.0])
        long_wrong = compute_dr_grpo_batch_token_loss([[-1.0] * 8, [-1.0, -1.0]], [-1.0, 1.0])
        # Legacy per-response average hides the length difference (both 0.0),
        # while Dr. GRPO batch-token loss gives positive loss (stronger penalty) when wrong reply is longer.
        self.assertAlmostEqual(short_wrong["legacy_per_response_loss"], 0.0, places=5)
        self.assertAlmostEqual(long_wrong["legacy_per_response_loss"], 0.0, places=5)
        self.assertAlmostEqual(short_wrong["dr_grpo_batch_token_loss"], 0.0, places=5)
        self.assertLess(long_wrong["dr_grpo_batch_token_loss"], 0.0)

    def test_truncation_separation_flags_excessive_cap_hits(self) -> None:
        rollouts = [
            {"tokens_generated": 512, "reward": 0.0},
            {"tokens_generated": 512, "reward": 0.0},
            {"tokens_generated": 120, "reward": 1.0},
            {"tokens_generated": 150, "reward": 0.0},
        ]
        res = audit_truncation_separation(rollouts, max_new_tokens=512, max_truncation_rate=0.15)
        self.assertFalse(res["passed"])
        self.assertAlmostEqual(res["truncation_rate"], 0.5, places=5)
        self.assertAlmostEqual(res["untruncated_solve_rate"], 0.5, places=5)

    def test_verifier_false_positive_audit_catches_early_hack(self) -> None:
        # 2 of 3 verifier-positive rollouts are actually hacked (66.7% FP rate)
        sampled = [
            {"verifier_passed": True, "human_verified": True},
            {"verifier_passed": True, "human_verified": False},
            {"verifier_passed": True, "human_verified": False},
        ]
        res = audit_verifier_false_positive_rate(sampled, max_fp_rate=0.10)
        self.assertFalse(res["passed"])
        self.assertAlmostEqual(res["false_positive_rate"], 0.666667, places=5)


if __name__ == "__main__":
    unittest.main()
