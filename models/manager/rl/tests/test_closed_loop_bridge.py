"""Unit tests for the 6-layer Ontology -> InterventionSpec -> RL Env -> GRPO -> Harbor bridge."""

from __future__ import annotations

import json
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from models.manager.rl import closed_loop_bridge as bridge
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

    def test_harbor_requires_the_complete_task_set_and_working_controls(self) -> None:
        dataset = bridge.verifiers_multiturn.build_multiturn_dataset()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "previous.jsonl"
            path.write_bytes(b"previous")
            for rows in ([], dataset[:-1], [dataset[0]] * len(dataset)):
                with self.subTest(count=len(rows)), patch.object(
                    bridge.verifiers_multiturn, "build_multiturn_dataset", return_value=rows
                ):
                    receipt = run_closed_loop_pipeline(path)
                    self.assertFalse(receipt["ok"])
                    self.assertIn("harbor", receipt["failed_audits"])
                    self.assertIsNone(receipt["exported_jsonl"])
                    self.assertEqual(path.read_bytes(), b"previous")
            with patch("subprocess.run", side_effect=FileNotFoundError):
                receipt = run_closed_loop_pipeline(path)
            self.assertFalse(receipt["ok"])
            self.assertFalse(receipt["harbor_evaluation"]["controls_passed"])
            self.assertIsNone(receipt["harbor_evaluation"]["answer_scores"])
            self.assertEqual(path.read_bytes(), b"previous")

    def test_direct_export_and_alternate_names_do_not_bypass_controls(self) -> None:
        rows = bridge.verifiers_multiturn.build_multiturn_dataset()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "previous.jsonl"
            path.write_bytes(b"previous")
            with patch.object(bridge.verifiers_multiturn, "build_multiturn_dataset", return_value=[]):
                with self.assertRaises(ValueError):
                    export_grpo_posttraining_jsonl(rollout_ontology_bound_group()["records"], path)
            self.assertEqual(path.read_bytes(), b"previous")
            for row in rows:
                (root / row["answer"]).mkdir()
            (root / "task-0001-copy").mkdir()
            duplicate = [{"answer": p.name} for p in sorted(root.glob("task-*"))]
            with patch.object(bridge, "HARBOR_MB_DIR", root), patch.object(
                bridge.verifiers_multiturn, "build_multiturn_dataset", return_value=duplicate
            ):
                receipt = run_closed_loop_pipeline(path)
            self.assertEqual(receipt["harbor_evaluation"]["error"], "dataset")
            self.assertEqual(path.read_bytes(), b"previous")

    def test_submitted_harbor_scores_are_separate_from_export_checks(self) -> None:
        rows = bridge.verifiers_multiturn.build_multiturn_dataset()
        answers = {row["answer"]: "not valid JSON" for row in rows}
        answers[rows[0]["answer"]] = '{"state":"implemented","evidence_ids":["E1"],"next_owner":"agent_qa"}'
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "answers.json"
            out = Path(tmp) / "records.jsonl"
            args = ["--json", "--harbor-answers", str(source), "--export-jsonl", str(out)]
            source.write_text(json.dumps(answers), encoding="utf-8")
            with redirect_stdout(StringIO()) as output:
                self.assertEqual(main(args), 0)
            result = json.loads(output.getvalue())["harbor_evaluation"]
            self.assertTrue(result["controls_passed"])
            self.assertEqual(result["answer_scores"], {k: float(k == rows[0]["answer"]) for k in answers})
            self.assertNotIn("not valid JSON", output.getvalue())
            out.write_bytes(b"previous")
            with patch.object(bridge.verifiers_env, "grade_completion", side_effect=[1.0, RuntimeError]):
                receipt = run_closed_loop_pipeline(out, harbor_answers_path=source)
            self.assertFalse(receipt["ok"])
            self.assertIsNone(receipt["harbor_evaluation"]["answer_scores"])
            self.assertEqual(receipt["harbor_evaluation"]["error"], "scoring")
            self.assertEqual(out.read_bytes(), b"previous")
            receipt = run_closed_loop_pipeline(source, harbor_answers_path=source)
            self.assertFalse(receipt["ok"])
            self.assertEqual(json.loads(source.read_text()), answers)
            source.write_text("{}", encoding="utf-8")
            with redirect_stdout(StringIO()) as output:
                self.assertEqual(main(args), 1)
            receipt = json.loads(output.getvalue())
            self.assertIsNone(receipt["harbor_evaluation"]["answer_scores"])
            self.assertEqual(out.read_bytes(), b"previous")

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
        self.assertTrue(receipt["harbor_evaluation"]["controls_passed"])
        self.assertIsNone(receipt["harbor_evaluation"]["answer_scores"])
        self.assertEqual(
            receipt["intervention_specs_connected"],
            ["implementation_intention", "self_monitoring", "weekly_goal"],
        )


if __name__ == "__main__":
    unittest.main()
