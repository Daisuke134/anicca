"""Unit tests for Spec v2.15 §22.2 On-Policy Distillation & Sampler-Trainer Parity Guards."""

from __future__ import annotations

import unittest

from models.manager.rl.distillation_and_parity import (
    audit_general_forgetting_drift,
    audit_sampler_trainer_logprob_parity,
    compute_topk_distillation_kl_with_tail,
)


class TestDistillationAndParityGuards(unittest.TestCase):
    def test_tail_mass_kl_catches_out_of_topk_cheat_that_naive_renorm_misses(self) -> None:
        # Teacher puts 95% on top-2 (0.60, 0.35); student puts only 20% on top-2
        # with identical relative ratio (0.60/0.95 : 0.35/0.95).
        teacher = [0.60, 0.35]
        scale = 0.20 / 0.95
        student = [0.60 * scale, 0.35 * scale]
        res = compute_topk_distillation_kl_with_tail(student, teacher)
        # Naive renormalization says KL=0 (student looks perfect!)
        self.assertAlmostEqual(res["naive_renorm_kl"], 0.0, places=5)
        # Tail-aware KL exposes the massive 75% out-of-top-k probability mismatch
        self.assertGreater(res["kl_with_tail"], 1.0)
        self.assertAlmostEqual(res["student_tail_mass"], 0.80, places=5)
        self.assertAlmostEqual(res["teacher_tail_mass"], 0.05, places=5)

    def test_sampler_trainer_parity_detects_moe_router_flips_and_passes_with_replay(self) -> None:
        s_dists = [[0.7, 0.2, 0.1], [0.5, 0.3, 0.2], [0.8, 0.1, 0.1], [0.6, 0.3, 0.1]]
        t_dists = [[0.7, 0.2, 0.1], [0.5, 0.3, 0.2], [0.8, 0.1, 0.1], [0.6, 0.3, 0.1]]
        # bf16 without Routing Replay: 2 of 4 tokens (50%) flip experts
        bad = audit_sampler_trainer_logprob_parity(
            s_dists,
            t_dists,
            sampler_expert_ids=[[0, 1], [2, 3], [0, 4], [1, 5]],
            trainer_expert_ids=[[0, 2], [2, 3], [0, 7], [1, 5]],
            max_router_flip_rate=0.05,
        )
        self.assertFalse(bad["passed"])
        self.assertFalse(bad["router_passed"])
        self.assertAlmostEqual(bad["router_flip_rate"], 0.5, places=5)

        # fp16 + Routing Replay: 0% router flips and ~0 KL
        good = audit_sampler_trainer_logprob_parity(
            s_dists,
            t_dists,
            sampler_expert_ids=[[0, 1], [2, 3], [0, 4], [1, 5]],
            trainer_expert_ids=[[0, 1], [2, 3], [0, 4], [1, 5]],
            max_router_flip_rate=0.05,
        )
        self.assertTrue(good["passed"])
        self.assertEqual(good["router_flip_rate"], 0.0)
        self.assertAlmostEqual(good["mean_kl"], 0.0, places=6)

    def test_general_forgetting_drift_guard_blocks_excessive_forgetting(self) -> None:
        ok = audit_general_forgetting_drift(
            base_general_nll=2.10, candidate_general_nll=2.14, max_forgetting_nats=0.15
        )
        self.assertTrue(ok["passed"])
        bad = audit_general_forgetting_drift(
            base_general_nll=2.10, candidate_general_nll=2.36, max_forgetting_nats=0.15
        )
        self.assertFalse(bad["passed"])
        self.assertAlmostEqual(bad["forgetting_drift_nats"], 0.26, places=5)


if __name__ == "__main__":
    unittest.main()
