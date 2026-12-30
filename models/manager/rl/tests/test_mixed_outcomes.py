"""How often does one scene yield both right and wrong answers from the same model?"""
import json
import unittest

from models.manager.rl.mixed_outcomes import grade, local_sampler, sample_scenes, scenes, summarize

QUIET = '{"choice":"pass","reply":""}'
SPEAK = '{"choice":"listen","reply":"Put the phone face down and take two slow breaths."}'


def row(scene, right):
    return {"scene": scene, "right": right, "valid": True, "locale": "en", "action": "pass"}


class TestSummary(unittest.TestCase):
    def test_a_scene_counts_as_mixed_only_with_both_outcomes(self):
        rows = ([row("a", r) for r in (True, True, False, True)] + [row("b", True)] * 4
                + [row("c", False)] * 4 + [row("d", r) for r in (False, False, True, False)])
        got = summarize(rows, k=4)
        self.assertEqual((got["scenes"], got["mixed"], got["always_right"], got["always_wrong"]), (4, 2, 1, 1))
        self.assertEqual((got["mixed_rate"], got["pass_at_1"], got["pass_at_k"]), (0.5, 0.5, 0.75))
        self.assertEqual(got["mixed_scenes"], ["a", "d"])

    def test_missing_rollouts_are_an_error_not_a_smaller_k(self):
        for rows in ([], [row("a", True)] * 3, [row("a", True)] * 5):
            with self.subTest(n=len(rows)), self.assertRaises(ValueError):
                summarize(rows, k=4)


class TestRollouts(unittest.TestCase):
    def test_a_broken_answer_is_wrong_and_never_counted_as_silence(self):
        wait = next(t for t in scenes() if t.restraint_required)
        self.assertTrue(grade(wait, QUIET)["right"])
        for bad in ("", "pass", '{"choice":"pass"}', '{"choice":"pass","reply":"hi"}',
                    '{"choice":"listen","reply":""}', '["pass"]'):
            with self.subTest(bad=bad):
                got = grade(wait, bad)
                self.assertFalse(got["right"] or got["valid"])
        self.assertFalse(grade(wait, SPEAK)["right"])

    def test_every_scene_gets_k_saved_rollouts_and_the_prompt_hides_the_answer(self):
        prompts = []

        def sampler(prompt):
            prompts.append(prompt)
            return QUIET, {"tokens": [1, 2], "token_logprobs": [-0.1, -0.2]}

        rows = list(sample_scenes(sampler, k=2))
        self.assertEqual(len(rows), 2 * len(scenes()))
        self.assertEqual(len({t.turn_id for t in scenes()}), len(scenes()))
        self.assertEqual(rows[0]["logprobs"]["tokens"], [1, 2])
        for item in ("restraint", "needs_intervention", "fit_topic", "s1_t0", "late_night_scroll"):
            self.assertFalse(any(item in p for p in prompts))
        got = summarize(rows, k=2)
        self.assertEqual((got["mixed"], got["always_wrong"]), (0, sum(t.needs_intervention for t in scenes())))
        json.dumps(rows)

    def test_the_sampler_only_talks_to_this_machine(self):
        for url in ("https://api.example.com/v1/chat/completions", "http://localhost.example.com/"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                local_sampler(url, None, 1.0)


if __name__ == "__main__":
    unittest.main()
