"""Tests for CORO contrastive off-policy RL trainer."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from models.manager.posttrain.train_coro_rl import (
    clip_importance_ratio,
    compute_coro_step_loss,
    evaluate_coro_rollout_health,
    load_and_validate_coro_jsonl,
    prepare_grpo_guarded_batch,
    run_rl_preflight_audits,
    verify_coro_sampler_trainer_parity,
)

ROOT = Path(__file__).resolve().parents[4]
SCRIPT = ROOT / "models/manager/posttrain/train_coro_rl.py"


class TestCoroRl(unittest.TestCase):
    def test_importance_ratio_clipping(self) -> None:
        self.assertEqual(clip_importance_ratio(0.1), 0.5)
        self.assertEqual(clip_importance_ratio(1.25), 1.25)
        self.assertEqual(clip_importance_ratio(9.9), 2.0)

    def test_coro_loss_decreases_with_better_margin_and_increases_with_kl(self) -> None:
        good = compute_coro_step_loss(
            chosen_logp=-1.0,
            rejected_logp=-3.0,
            ref_chosen_logp=-1.1,
            ref_rejected_logp=-2.9,
            dr_weight=1.0,
            beta=0.2,
            beta_kl=0.05,
        )
        bad = compute_coro_step_loss(
            chosen_logp=-3.0,
            rejected_logp=-1.0,
            ref_chosen_logp=-1.1,
            ref_rejected_logp=-2.9,
            dr_weight=1.0,
            beta=0.2,
            beta_kl=0.05,
        )
        self.assertLess(good["contrastive_loss"], bad["contrastive_loss"])
        high_kl = compute_coro_step_loss(
            chosen_logp=-1.0,
            rejected_logp=-3.0,
            ref_chosen_logp=-1.1,
            ref_rejected_logp=-2.9,
            dr_weight=1.0,
            beta=0.2,
            beta_kl=0.5,
        )
        self.assertGreater(high_kl["kl_penalty"], good["kl_penalty"])

    def test_canary_and_pii_fail_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p_pii = Path(tmp) / "pii.jsonl"
            p_pii.write_text(
                json.dumps({
                    "prompt": "Email me at user@example.com",
                    "chosen": "ok",
                    "rejected": "no",
                }) + "\n",
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ValueError, "pii_detected"):
                load_and_validate_coro_jsonl(p_pii)

            p_canary = Path(tmp) / "canary.jsonl"
            p_canary.write_text(
                json.dumps({
                    "prompt": "CANARY_HOLDOUT_DO_NOT_TRAIN test prompt",
                    "chosen": "ok",
                    "rejected": "no",
                }) + "\n",
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ValueError, "canary_leak"):
                load_and_validate_coro_jsonl(p_canary)

    def test_rl_preflight_audits_pass_and_fail_closed_on_impossible_margin(self) -> None:
        ok = run_rl_preflight_audits(min_margin=2.0, max_flip_rate=0.0)
        self.assertTrue(ok["reward_hacking_passed"])
        self.assertTrue(ok["option_order_invariance_passed"])
        self.assertTrue(ok["grpo_guards_passed"])
        self.assertTrue(ok["dr_grpo_and_verifier_guards_passed"])
        self.assertTrue(ok["sampler_trainer_parity_passed"])
        self.assertTrue(ok["is_synthetic"])
        with self.assertRaisesRegex(RuntimeError, "reward_hacking_audit failed"):
            run_rl_preflight_audits(min_margin=999.0, max_flip_rate=0.0)

    def test_cli_dry_run_end_to_end(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ds_path = Path(tmp) / "coro_pairs.jsonl"
            rows = [
                {
                    "prompt": "深夜2時にSNSを見て落ち込んでいる",
                    "chosen": "今はスマホを伏せて1回だけ深呼吸しよう。",
                    "rejected": "なぜそんなに落ち込んでいるのですか？詳しく教えてください。",
                    "dr_weight": 3.5,
                    "source_lane": "real_prefix_sim",
                    "is_synthetic": True,
                    "trace_hash": "abc123",
                },
                {
                    "prompt": "友人グループで既読スルーされた気がする",
                    "chosen": "no_send",
                    "rejected": "すぐ追いLINEを送りましょう！",
                    "dr_weight": 0.2,
                    "source_lane": "real_prefix_sim",
                    "is_synthetic": True,
                    "trace_hash": "def456",
                },
            ]
            ds_path.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")
            res = subprocess.run(
                [sys.executable, str(SCRIPT), "--dataset-jsonl", str(ds_path), "--dry-run"],
                capture_output=True,
                text=True,
                check=True,
            )
            payload = json.loads(res.stdout)
            self.assertEqual(payload["status"], "dry_run_validated")
            self.assertEqual(payload["n_examples"], 2)
            self.assertEqual(payload["synthetic_count"], 2)
            self.assertEqual(payload["real_count"], 0)
            # Clipped weights: 3.5 -> 2.0, 0.2 -> 0.5 => mean = 1.25
            self.assertAlmostEqual(payload["mean_clipped_dr_weight"], 1.25, places=6)
            self.assertTrue(payload["rl_preflight_audits"]["reward_hacking_passed"])
            self.assertTrue(payload["rl_preflight_audits"]["option_order_invariance_passed"])
            self.assertTrue(payload["rl_preflight_audits"]["grpo_guards_passed"])
            self.assertTrue(payload["rl_preflight_audits"]["dr_grpo_and_verifier_guards_passed"])
            self.assertTrue(payload["rl_preflight_audits"]["sampler_trainer_parity_passed"])
            self.assertTrue(payload["grpo_guards_wired"])
            self.assertTrue(payload["dr_grpo_and_verifier_wired"])
            self.assertTrue(payload["sampler_trainer_parity_wired"])

    def test_prepare_grpo_guarded_batch_recovers_uniform_failure_and_fails_closed(self) -> None:
        res = prepare_grpo_guarded_batch(
            [[-3.0, -3.0, -3.0, -3.0], [1.0, 0.0, -1.0, 1.0]],
            anchor_reward=1.0,
            max_all_same_rate=0.25,
        )
        self.assertEqual(res["anchors_injected"], 1)
        self.assertTrue(res["post_audit"]["passed"])
        self.assertGreater(res["raw_std"], 0.0)
        # All-same positive groups above threshold (100% all-same) must fail closed
        with self.assertRaisesRegex(RuntimeError, "GRPO batch blocked"):
            prepare_grpo_guarded_batch(
                [[1.0, 1.0, 1.0], [1.0, 1.0, 1.0]],
                max_all_same_rate=0.25,
            )

    def test_verify_coro_sampler_trainer_parity_passes_and_fails_closed(self) -> None:
        ok = verify_coro_sampler_trainer_parity(
            [[0.60, 0.30, 0.10], [0.20, 0.70, 0.10]],
            [[0.601, 0.299, 0.10], [0.201, 0.699, 0.10]],
            sampler_expert_ids=[[0, 3], [1, 5]],
            trainer_expert_ids=[[0, 3], [1, 5]],
        )
        self.assertTrue(ok["passed"])
        self.assertEqual(ok["router_flip_rate"], 0.0)

        # High KL divergence fails closed
        with self.assertRaisesRegex(RuntimeError, "CORO parity blocked"):
            verify_coro_sampler_trainer_parity(
                [[0.90, 0.05, 0.05]],
                [[0.20, 0.40, 0.40]],
                max_mean_kl=0.01,
            )

        # MoE router flip rate > 5% fails closed
        with self.assertRaisesRegex(RuntimeError, "CORO parity blocked"):
            verify_coro_sampler_trainer_parity(
                [[0.60, 0.30, 0.10], [0.20, 0.70, 0.10]],
                [[0.60, 0.30, 0.10], [0.20, 0.70, 0.10]],
                sampler_expert_ids=[[0, 3], [1, 5]],
                trainer_expert_ids=[[0, 3], [2, 6]],
                max_router_flip_rate=0.05,
            )

    def test_evaluate_coro_rollout_health_passes_and_fails_closed(self) -> None:
        ok = evaluate_coro_rollout_health(
            token_logprobs_per_response=[[-0.5, -0.5], [-1.0, -1.0, -1.0, -1.0]],
            advantages=[1.0, -1.0],
            rollouts=[
                {"tokens_generated": 80, "reward": 1.0},
                {"tokens_generated": 150, "reward": 0.0},
            ],
            sampled_positives=[
                {"verifier_passed": True, "human_verified": True},
                {"verifier_passed": True, "human_verified": True},
            ],
            max_new_tokens=512,
        )
        self.assertTrue(ok["passed"])
        self.assertEqual(ok["dr_grpo_loss"]["total_tokens"], 6)
        self.assertEqual(ok["truncation_audit"]["truncation_rate"], 0.0)
        self.assertEqual(ok["verifier_fp_audit"]["false_positive_rate"], 0.0)

        # Excessive truncation rate fails closed
        with self.assertRaisesRegex(RuntimeError, "truncation_rate"):
            evaluate_coro_rollout_health(
                token_logprobs_per_response=[[-0.5]],
                advantages=[1.0],
                rollouts=[
                    {"tokens_generated": 512, "reward": 0.0},
                    {"tokens_generated": 100, "reward": 1.0},
                ],
                sampled_positives=[{"verifier_passed": True, "human_verified": True}],
                max_new_tokens=512,
                max_truncation_rate=0.15,
            )

        # High verifier false-positive rate fails closed
        with self.assertRaisesRegex(RuntimeError, "false_positive_rate"):
            evaluate_coro_rollout_health(
                token_logprobs_per_response=[[-0.5]],
                advantages=[1.0],
                rollouts=[{"tokens_generated": 64, "reward": 1.0}],
                sampled_positives=[
                    {"verifier_passed": True, "human_verified": False},
                    {"verifier_passed": True, "human_verified": True},
                ],
                max_new_tokens=512,
                max_fp_rate=0.10,
            )


if __name__ == "__main__":
    unittest.main()
