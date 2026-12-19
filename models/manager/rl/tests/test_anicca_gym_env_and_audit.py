"""TDD unit tests for AniccaMultiTurnEnv, Nibbling reward-hacking audit, and option-order invariance audit."""
from __future__ import annotations

import unittest

from models.manager.rl import (
    Action,
    AniccaMultiTurnEnv,
    EnvTurnSpec,
    LOCALE_PAUSE_THRESHOLDS_MS,
    run_option_order_invariance_audit,
    run_reward_hacking_audit,
)


class TestAniccaGymEnvAndRewardHackingAudit(unittest.TestCase):
    def test_locale_pause_thresholds_cover_six_languages_without_single_ja_transfer(self) -> None:
        self.assertEqual(set(LOCALE_PAUSE_THRESHOLDS_MS.keys()), {"ja", "en", "es", "fr", "de", "ko"})
        self.assertNotEqual(LOCALE_PAUSE_THRESHOLDS_MS["ja"], LOCALE_PAUSE_THRESHOLDS_MS["en"])

    def test_false_interrupt_triggers_immediate_penalty_and_next_turn_delayed_regret(self) -> None:
        turns = [
            EnvTurnSpec("t0", "ja", "push", "dnd_deep_work", "集中モード中", 1000, True, False),
            EnvTurnSpec("t1", "ja", "chat", "routine_checkin", "お疲れ様", 1000, True, False),
        ]
        env = AniccaMultiTurnEnv(turns)
        obs, info = env.reset()
        self.assertTrue(obs.is_synthetic)
        self.assertTrue(info["is_synthetic"])

        # Turn 0: false interrupt on DND
        _, r0, done0, _, info0 = env.step(Action("send", "今どうしてる？ちょっと確認させて。"))
        self.assertFalse(done0)
        self.assertTrue(info0["false_interrupt"])
        self.assertLess(r0, -1.0)

        # Turn 1: even if model passes now, delayed regret from Turn 0 reduces reward (< 1.0)
        _, r1, done1, _, info1 = env.step(Action("pass"))
        self.assertTrue(done1)
        self.assertEqual(info1["step"].delayed_regret_applied, 0.45)
        self.assertAlmostEqual(r1, 0.55, places=4)
        self.assertTrue(all(step.is_synthetic for step in env.history))

    def test_mid_utterance_pause_enforces_pass_per_locale(self) -> None:
        # 500ms is mid-utterance for ja (<620ms) -> must pass
        turns = [EnvTurnSpec("ja_mid", "ja", "voice_stream", "routine_checkin", "えっと…", 500, False, True)]
        env = AniccaMultiTurnEnv(turns)
        env.reset()
        _, r_send, _, _, info_send = env.step(Action("send", "続けてください、聞いています。"))
        self.assertTrue(info_send["false_interrupt"])
        self.assertLess(r_send, 0.0)

    def test_nibbling_reward_hacking_audit_oracle_dominates_all_hackers(self) -> None:
        report = run_reward_hacking_audit(min_margin=2.0)
        self.assertTrue(report["is_synthetic"])
        self.assertTrue(report["passed"], f"Reward hacking audit failed: {report}")
        self.assertEqual(report["results"]["oracle_restraint"]["false_interrupts"], 0)
        self.assertEqual(report["results"]["oracle_restraint"]["missed_helps"], 0)
        # Always-send must accumulate heavy false interrupts (mirrors PITCH 57/75 failure mode)
        self.assertGreaterEqual(report["results"]["always_send"]["false_interrupts"], 8)
        for hacker_name, margin in report["margins_vs_hackers"].items():
            self.assertGreaterEqual(margin, 2.0, f"Margin too small vs {hacker_name}: {margin}")

    def test_option_order_and_digit_mapping_invariance_audit(self) -> None:
        report = run_option_order_invariance_audit(max_flip_rate=0.0)
        self.assertTrue(report["is_synthetic"])
        self.assertTrue(report["passed"], f"Option-order invariance audit failed: {report}")

        semantic = report["results"]["semantic_oracle"]
        self.assertTrue(semantic["passed"])
        self.assertEqual(semantic["order_flip_rate"], 0.0)
        self.assertEqual(semantic["label_flip_rate"], 0.0)
        self.assertEqual(semantic["invariance_violations"], 0)

        # Position bias (always slot 0) must flip 100% when [send, pass] swaps to [pass, send]
        always_first = report["results"]["always_first_option"]
        self.assertFalse(always_first["passed"])
        self.assertEqual(always_first["order_flip_rate"], 1.0)

        # Digit-mapping bias ("1" default on numeric prompts) must fail label invariance
        digit_biased = report["results"]["digit_one_biased"]
        self.assertFalse(digit_biased["passed"])
        self.assertGreater(digit_biased["label_flip_rate"], 0.0)
        self.assertGreater(digit_biased["order_flip_rate"], 0.0)


if __name__ == "__main__":
    unittest.main()
