"""Unit tests for the 6-layer Ontology -> InterventionSpec -> RL Env -> GRPO -> Harbor bridge."""

from __future__ import annotations

import json
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from models.manager.rl.anicca_gym_env import Action, Observation
from models.manager.rl.closed_loop_bridge import (
    export_grpo_posttraining_jsonl,
    main,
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

    def test_reward_is_not_an_observation_of_target_behavior(self) -> None:
        records = rollout_ontology_bound_group()["records"]
        self.assertTrue(any(r["action_kind"] == "send" and r["raw_reward"] > 0 for r in records))
        self.assertTrue(any(r["action_kind"] == "pass" for r in records))
        for row in records:
            self.assertTrue(row["target_outcome"])
            self.assertIsNone(row["target_outcome_verified"])
        receipt = run_closed_loop_pipeline()
        self.assertEqual(receipt["target_outcomes_unobserved"], len(records))

    def test_reject_observed_or_unmarked_rows_before_starting_export(self) -> None:
        record = rollout_ontology_bound_group()["records"][0]
        good = dict(record, target_outcome_verified=None)
        missing = good.copy()
        del missing["target_outcome_verified"]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "saved.jsonl"
            for bad in (dict(good, target_outcome_verified=True),
                        dict(good, target_outcome_verified=False),
                        missing, dict(good, is_synthetic=False)):
                with self.subTest(row=bad):
                    path.write_text("previous\n", encoding="utf-8")
                    with self.assertRaises(ValueError):
                        export_grpo_posttraining_jsonl([good, bad], path)
                    self.assertEqual(path.read_text(encoding="utf-8"), "previous\n")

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

    def test_each_audit_requires_explicit_pass_before_export(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "saved.jsonl"
            path.write_bytes(b"previous")
            for function, reason in (
                ("run_reward_hacking_audit", "reward_hacking"),
                ("audit_grpo_group_collapse", "grpo_collapse"),
            ):
                for audit in ({"passed": False}, {}, None, {"passed": 1}, {"passed": "true"}, {"passed": object()}):
                    with self.subTest(function=function, audit=audit), patch(
                        f"models.manager.rl.closed_loop_bridge.{function}", return_value=audit
                    ):
                        with redirect_stdout(StringIO()) as output:
                            code = main(["--json", "--export-jsonl", str(path)])
                        self.assertNotEqual(code, 0)
                        receipt = json.loads(output.getvalue())
                        self.assertIs(receipt["ok"], False)
                        self.assertEqual(receipt["failed_audits"], [reason])
                        self.assertIsNone(receipt["exported_jsonl"])
                        self.assertEqual(path.read_bytes(), b"previous")
                        with redirect_stdout(StringIO()) as text:
                            self.assertNotEqual(main([]), 0)
                        self.assertNotIn("OK", text.getvalue())
                        self.assertIn(reason, text.getvalue())

    def test_passing_audits_allow_pipeline_export(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "training.jsonl"
            receipt = run_closed_loop_pipeline(path)
            self.assertEqual(receipt["exported_jsonl"], str(path))
            self.assertEqual(len(path.read_bytes().splitlines()), 36)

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
