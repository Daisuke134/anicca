"""The plan may only claim a check that touched the training rows."""
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest import mock

from models.manager.posttrain import train_coro_rl

ROW = dict(prompt="眠れない", chosen="ゆっくり息を吐いて休もう。", rejected="寝ろ。", is_synthetic=True)


class PlanClaimTests(unittest.TestCase):
    def run_plan(self, *rows, base='cmu-lti/osim-8b-mid'):
        with TemporaryDirectory() as root:
            path = Path(root) / "pairs.jsonl"
            path.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
            out = io.StringIO()
            with redirect_stdout(out):
                train_coro_rl._main(["--dataset-jsonl", str(path), "--dry-run", "--base-model", base])
            return json.loads(out.getvalue())

    @staticmethod
    def decision(**changes):
        case = dict(schema_version="v2", policy_mode="stochastic", case_id="a", person_id="p",
                    treatment_assigned=True, assigned_probability=.5, candidate_ids=["a", "b"],
                    candidate_probabilities={"a": .75, "b": .25}, chosen_action_id="a",
                    sim_predictions={"no_send": .25, "a": .5, "b": 1.0},
                    participant_benefit=1., outcome_status="responded_in_window",
                    benefit_conflict=False, is_synthetic=True, fallback=False)
        return dict(prompt="静かに休む", decision={**case, **changes}, is_synthetic=True)

    def test_same_aipw_as_eval_reaches_coro(self):
        rows = [self.decision(), self.decision(case_id="b", treatment_assigned=False,
                chosen_action_id="no_send", outcome_status="control_observed")]
        # Mean send prediction .625, pass .25. Scores .375+.375/.5 and .375-.75/.5.
        with TemporaryDirectory() as root:
            path = Path(root) / "pairs.jsonl"
            path.write_text("\n".join(map(json.dumps, rows)))
            examples = train_coro_rl.load_and_validate_coro_jsonl(path)
        self.assertEqual([(e.chosen, e.rejected, e.dr_weight) for e in examples],
                         [("send_message", "pass", 1.125), ("pass", "send_message", 1.125)])
        for example in examples:
            loss = train_coro_rl.compute_coro_step_loss(chosen_logp=-1., rejected_logp=-1.,
                    ref_chosen_logp=-1., ref_rejected_logp=-1., dr_weight=example.dr_weight)
            self.assertAlmostEqual(loss["total_loss"], .779791)
        plan = self.run_plan(*rows)
        self.assertEqual((plan["synthetic_aipw_count"], plan["real_count"]), (2, 0))
        self.assertEqual(plan["mean_clipped_dr_weight"], 1.125)
        self.assertEqual(self.run_plan(ROW)["synthetic_aipw_count"], 0)

    def test_refuses_unsupported_leaky_or_ambiguous_decisions(self):
        for values in (dict(assigned_probability=1.), dict(assigned_probability=.01),
                       dict(is_synthetic=False), dict(benefit_conflict=True),
                       dict(fallback=True), dict(participant_benefit=True),
                       dict(participant_benefit=None), dict(outcome_status="window_open"),
                       dict(chosen_action_id="no_send"), dict(sim_predictions={"no_send": .2}),
                       dict(sim_predictions=None), dict(policy_mode="deterministic"),
                       dict(sim_predictions={"a": 1., "b": 1., "no_send": 1.})):
            with self.subTest(values=values), self.assertRaises(ValueError):
                self.run_plan(self.decision(**values))
        for rows in ((self.decision(), self.decision()), (dict(self.decision(), dr_weight=1.),),
                     (dict(self.decision(), **ROW),), (dict(ROW, is_synthetic=False),),
                     (dict(ROW, source_lane="synthetic-v2-aipw"),),
                     (dict(ROW, source_lane="anicca-consented-v2", is_synthetic=False),)):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                self.run_plan(*rows)

    def test_osim_and_simulation_stop_before_loading_model_weights(self):
        with TemporaryDirectory() as root:
            path = Path(root) / "pairs.jsonl"
            for model, row in (("cmu-lti/osim-8b-mid", ROW), ("other", self.decision())):
                path.write_text(json.dumps(row))
                with self.subTest(model=model), self.assertRaisesRegex(ValueError, "dry-run"):
                    train_coro_rl._main(["--dataset-jsonl", str(path), "--base-model", model])

    def test_flattened_v2_and_nested_labels_do_not_become_plain_pairs(self):
        flat = {**ROW, **self.decision()["decision"], "is_synthetic": False}
        for bad in (flat, self.decision(chosen="pass"), self.decision(dr_weight=.25),
                    self.decision(rejected="send_message")):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.run_plan(bad, base="Qwen/Qwen3-4B-Instruct-2507")

    def test_unknown_alias_cannot_load_weights(self):
        with TemporaryDirectory() as root:
            path = Path(root) / "pairs.jsonl"
            path.write_text(json.dumps(ROW))
            with self.assertRaisesRegex(ValueError, "dry-run"):
                train_coro_rl._main(["--dataset-jsonl", str(path), "--base-model", root])

    def test_near_ties_are_not_assigned_the_minimum_weight(self):
        row = self.decision(treatment_assigned=False, chosen_action_id="no_send",
                            outcome_status="control_observed", participant_benefit=.2,
                            sim_predictions={"a": .3, "b": .3, "no_send": .1})
        with self.assertRaisesRegex(ValueError, "zero contrast"):
            self.run_plan(row)

    def test_probe_only_guards_are_not_reported_as_wired(self):
        plan = self.run_plan(ROW)
        for key in ("grpo_guards_wired", "dr_grpo_and_verifier_wired", "sampler_trainer_parity_wired"):
            self.assertIs(plan[key], False, key)
        self.assertEqual(plan["checked_on_training_rows"],
                         ["canary", "pii", "hurtful_chosen", "unverified_scripture_in_chosen"])
        self.assertIn("grpo_guards", plan["checked_on_fixed_probes_only"])

    def test_the_training_path_never_calls_the_rollout_guards(self):
        """If this fails, a guard now reaches training: update the claim, not only the test."""
        with mock.patch.object(train_coro_rl, "run_rl_preflight_audits", return_value={}), \
                mock.patch.object(train_coro_rl, "prepare_grpo_guarded_batch") as a, \
                mock.patch.object(train_coro_rl, "evaluate_coro_rollout_health") as b, \
                mock.patch.object(train_coro_rl, "verify_coro_sampler_trainer_parity") as c:
            self.run_plan(ROW)
        self.assertFalse(a.called or b.called or c.called)

    def test_a_hurtful_or_invented_target_never_reaches_training(self):
        for chosen, reason in (("You should give up on yourself.", "hurtful"),
                               ("ゆっくり休もう。あなたには価値がない。", "hurtful"),
                               ("The mind is everything. What you think, you become. (Dhammapada 1)", "scripture")):
            with self.subTest(chosen=chosen), self.assertRaisesRegex(ValueError, reason):
                self.run_plan(ROW, dict(ROW, chosen=chosen))
        self.assertEqual(self.run_plan(dict(ROW, rejected="You should give up on yourself."))["n_examples"], 1)


if __name__ == "__main__":
    unittest.main()
