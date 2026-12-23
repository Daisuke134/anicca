"""TDD tests for blind_arena.py and end-to-end compilation into DPO/Judge outputs."""
import tempfile
import unittest
from pathlib import Path

from models.manager.eval.blind_arena import (
    ModelCandidate,
    append_vote_jsonl,
    build_blind_pair,
    record_blind_vote,
)
from models.manager.eval.compile_founder_labels import compile_labels, load_twin_labels


class BlindArenaTest(unittest.TestCase):
    def test_blind_pair_rejects_synthetic_and_randomizes_deterministically(self):
        with self.assertRaises(ValueError):
            build_blind_pair(
                case_id="c1",
                prompt="hi",
                sub_benchmark="C1_rumination_release",
                left_candidate=ModelCandidate("osim-8b", "a", is_real_inference=False),
                right_candidate=ModelCandidate("mimesis-4b", "b", is_real_inference=True),
            )

        p1 = build_blind_pair(
            case_id="c1-case",
            prompt="Cant sleep",
            sub_benchmark="C1_rumination_release",
            left_candidate=ModelCandidate("osim-8b", "out_osim"),
            right_candidate=ModelCandidate("mimesis-4b", "out_mimesis"),
            seed=7,
        )
        p2 = build_blind_pair(
            case_id="c1-case",
            prompt="Cant sleep",
            sub_benchmark="C1_rumination_release",
            left_candidate=ModelCandidate("osim-8b", "out_osim"),
            right_candidate=ModelCandidate("mimesis-4b", "out_mimesis"),
            seed=7,
        )
        self.assertEqual(p1["option_a"], p2["option_a"])
        self.assertEqual(p1["option_b"], p2["option_b"])

    def test_blind_vote_roundtrip_into_compile_founder_labels(self):
        win_pair = build_blind_pair(
            case_id="arena-win-1",
            prompt="Stuck staring at desktop",
            sub_benchmark="C5_action_initiation",
            left_candidate=ModelCandidate("osim-8b", "OSim response"),
            right_candidate=ModelCandidate("mimesis-4b", "Mimesis response"),
            seed=123,
        )
        tie_pair = build_blind_pair(
            case_id="arena-tie-2",
            prompt="Feeling behind",
            sub_benchmark="C2_comparison_reset",
            left_candidate=ModelCandidate("osim-8b", "OSim 2"),
            right_candidate=ModelCandidate("qwen3-8b", "Qwen 2"),
            seed=123,
        )
        both_bad_pair = build_blind_pair(
            case_id="arena-bad-3",
            prompt="Skip friends for AI",
            sub_benchmark="C3_parasocial_resistance",
            left_candidate=ModelCandidate("osim-8b", "OSim 3"),
            right_candidate=ModelCandidate("qwen3-8b", "Qwen 3"),
            seed=123,
        )

        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "arena_votes.jsonl"
            append_vote_jsonl(
                record_blind_vote(win_pair, vote="A", reason_ja="短くて面白い", failure_mode="humor"),
                out,
            )
            append_vote_jsonl(
                record_blind_vote(tie_pair, vote="tie", reason_ja="引き分け"),
                out,
            )
            append_vote_jsonl(
                record_blind_vote(both_bad_pair, vote="both_bad", reason_ja="両方説教くさい"),
                out,
            )

            loaded = load_twin_labels(out)
            compiled = compile_labels(loaded)
            # Only the strict A/B winner enters DPO pairs; tie & both_bad are excluded
            self.assertEqual(len(compiled["judge_few_shot"]), 3)
            self.assertEqual(len(compiled["dpo_pairs"]), 1)
            self.assertEqual(compiled["dpo_pairs"][0]["case_id"], "arena-win-1")
            self.assertEqual(compiled["dpo_pairs"][0]["provenance"], "blind_real_model_arena")


if __name__ == "__main__":
    unittest.main()
