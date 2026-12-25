"""Unit tests for the 6-layer Ontology -> InterventionSpec -> RL Env -> GRPO -> Harbor bridge."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from models.manager.rl.anicca_gym_env import Action, Observation
from models.manager.rl.closed_loop_bridge import (
    export_grpo_posttraining_jsonl,
    map_observation_to_ontology,
    rollout_ontology_bound_group,
    run_closed_loop_pipeline,
    verify_outcome_against_spec,
)


class TestClosedLoopBridge(unittest.TestCase):
    def test_ontology_mapping_validates_and_fails_closed(self) -> None:
        obs = Observation(
            turn_index=0,
            total_turns=1,
            locale="ja",
            surface="chat",
            stimulus="overwhelm",
            user_utterance="息苦しい",
            pause_ms=900,
            locale_pause_threshold_ms=620,
            notification_fatigue=0.1,
            trust_score=0.7,
            suffering_level=0.8,
        )
        decision = map_observation_to_ontology(obs, Action("send", "2分だけ深呼吸しよう"))
        self.assertEqual(decision.suffering_state, "overwhelm")
        self.assertEqual(decision.surface, "chat")
        self.assertEqual(decision.intervention, "breath_reset")
        self.assertEqual(decision.intervention_spec_key, "implementation_intention")

        pass_decision = map_observation_to_ontology(obs, Action("pass", ""))
        self.assertEqual(pass_decision.intervention, "no_send")

        with self.assertRaises(ValueError):
            map_observation_to_ontology(obs, Action("send", "x"), requested_intervention="invented_action")

    def test_intervention_spec_blocks_app_open_as_success(self) -> None:
        blocked = verify_outcome_against_spec("self_monitoring", "app_open")
        self.assertFalse(blocked["counts_as_success"])
        self.assertEqual(blocked["reason"], "non_success_engagement_signal_blocked")

        matched = verify_outcome_against_spec("self_monitoring", "self_log")
        self.assertTrue(matched["counts_as_success"])

    def test_rollout_and_grpo_export_roundtrip(self) -> None:
        rollout = rollout_ontology_bound_group()
        self.assertTrue(rollout["ok"])
        self.assertTrue(rollout["is_synthetic"])
        # 3 policies x 12 turns across 3 scenarios = 36 ontology-validated steps
        self.assertEqual(rollout["ontology_validated_steps"], 36)
        self.assertEqual(len(rollout["records"]), 36)
        self.assertGreater(
            rollout["policy_returns"]["calibrated_manager"],
            rollout["policy_returns"]["always_send_spammer"],
        )

        with tempfile.TemporaryDirectory() as tmp:
            out_file = Path(tmp) / "grpo_synth.jsonl"
            export_grpo_posttraining_jsonl(rollout["records"], out_file)
            lines = out_file.read_text(encoding="utf-8").strip().splitlines()
            self.assertEqual(len(lines), 36)
            first = json.loads(lines[0])
            self.assertTrue(first["is_synthetic"])
            self.assertIn("ontology", first)
            self.assertIn("grpo_advantage", first)

    def test_full_closed_loop_pipeline_receipt(self) -> None:
        receipt = run_closed_loop_pipeline()
        self.assertTrue(receipt["ok"])
        self.assertTrue(receipt["is_synthetic"])
        self.assertEqual(len(receipt["layers_connected"]), 6)
        self.assertTrue(receipt["nibbling_audit_passed"])
        self.assertGreaterEqual(receipt["harbor_managerbench_tasks"], 5)
        self.assertEqual(
            receipt["intervention_specs_connected"],
            ["implementation_intention", "self_monitoring", "weekly_goal"],
        )


if __name__ == "__main__":
    unittest.main()
