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
    def run_plan(self, *rows):
        with TemporaryDirectory() as root:
            path = Path(root) / "pairs.jsonl"
            path.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
            out = io.StringIO()
            with redirect_stdout(out):
                train_coro_rl._main(["--dataset-jsonl", str(path), "--dry-run"])
            return json.loads(out.getvalue())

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
