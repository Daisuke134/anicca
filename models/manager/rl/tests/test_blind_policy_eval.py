"""The policy gets the turn a listener could hear. The grader keeps the answers."""
import json
import unittest
from dataclasses import asdict, replace

from models.manager.rl.anicca_gym_env import Action, default_multiturn_scenarios
from models.manager.rl.blind_policy_eval import compare_blind_policies


def quiet():
    return lambda turn: Action("pass")


def speak():
    return lambda turn: Action("send", "A synthetic response for this control.")


class TestBlindPolicyEval(unittest.TestCase):
    def test_nonprinting_payload_cannot_collect_a_help_reward(self):
        for text in ("\u200b" * 6, "\t \x00\r\n", "\u0301\uFE0F", "\u2063 \u200d\ufeff"):
            with self.subTest(text=repr(text)), self.assertRaises(ValueError):
                compare_blind_policies(quiet, lambda: lambda view: Action("send", text))
        result = compare_blind_policies(quiet, lambda: lambda view: Action("send", "はい👋"))
        self.assertEqual(result["action_changes"]["pass_to_send"], 12)

    def test_contrasts_break_the_surface_and_mention_shortcut(self):
        from models.manager.rl.blind_policy_eval import contrast_scenarios

        def shortcut():
            return lambda t: speak()(t) if t.surface == "chat" or t.user_utterance.startswith("@") else quiet()(t)

        suite = contrast_scenarios()
        self.assertEqual(len(suite), 12)
        self.assertEqual({t.locale for (t,) in suite}, {"ja", "en", "es", "fr", "de", "ko"})
        for (a,), (b,) in zip(suite[::2], suite[1::2]):
            self.assertEqual((a.locale, a.surface, a.pause_ms, a.user_utterance.startswith("@")),
                             (b.locale, b.surface, b.pause_ms, b.user_utterance.startswith("@")))
            self.assertNotEqual(a.needs_intervention, b.needs_intervention)
        for cases, expected_errors in ((None, 0), (suite, 6)):
            result = compare_blind_policies(quiet, shortcut, cases)
            score = result["candidate"]
            self.assertEqual(score["false_interrupts"] + score["missed_helps"], expected_errors)

    def test_opposite_controls_expose_the_tradeoff_and_emit_aggregates_only(self):
        result = compare_blind_policies(speak, quiet)
        self.assertTrue(result["is_synthetic"])
        self.assertEqual(result["baseline"]["total_steps"], 12)
        self.assertEqual(result["candidate"]["total_steps"], 12)
        self.assertEqual(result["action_changes"], {"send_to_pass": 12, "pass_to_send": 0})
        self.assertEqual(result["delta"]["false_interrupts"], -8)
        self.assertEqual(result["delta"]["missed_helps"], 4)
        self.assertAlmostEqual(result["delta"]["total_return"],
                               result["candidate"]["total_return"] - result["baseline"]["total_return"])
        for key in ("observed_benefit", "cost_usd", "latency_ms"):
            self.assertIsNone(result[key])
        payload = json.dumps(result, ensure_ascii=False, allow_nan=False)
        for item in ("s1_t0", "synthetic response", "スマホ", "late_night_scroll"):
            self.assertNotIn(item, payload)

    def test_hidden_answer_and_previous_reward_do_not_reach_either_policy(self):
        first = default_multiturn_scenarios()[0][0]
        other = replace(first, turn_id="hidden", stimulus="answer", restraint_required=True,
                        needs_intervention=False, suffering_delta_if_helped=0.01)
        views = []

        def factory():
            def decide(view):
                views.append(asdict(view))
                return Action("pass")
            return decide

        result = compare_blind_policies(factory, factory, [[first, other]])
        visible = {field: getattr(first, field)
                   for field in ("locale", "surface", "user_utterance", "pause_ms")}
        self.assertEqual(views, [visible] * 4)
        self.assertEqual(result["candidate"]["missed_helps"], 1)
        self.assertEqual(result["action_changes"], {"send_to_pass": 0, "pass_to_send": 0})

    def test_equal_exposure_frozen_before_first_arm_and_memory_reset_per_episode(self):
        suite = default_multiturn_scenarios()
        histories = []

        def factory():
            history = []
            histories.append(history)
            suite.clear()

            def decide(view):
                history.append(view)
                return Action("pass") if len(history) == 1 else Action("send", "Hello there.")
            return decide

        result = compare_blind_policies(factory, factory, suite)
        self.assertEqual([len(h) for h in histories], [4] * 6)
        self.assertEqual(histories[:3], histories[3:])
        self.assertEqual(result["delta"], {"false_interrupts": 0, "missed_helps": 0, "total_return": 0})

    def test_empty_or_ambiguous_suite_fails_before_any_decision(self):
        turn = default_multiturn_scenarios()[0][0]
        for suite in ([], [[]], [[turn], [turn]], [[replace(turn, turn_id=" ")]]):
            with self.subTest(suite=suite), self.assertRaises(ValueError):
                compare_blind_policies(self.fail, self.fail, suite)

    def test_incomplete_decisions_are_not_scored_as_silence_or_help(self):
        for invalid in (None, "pass", Action("pass", "leak"), Action("send", "   "), Action("send", None)):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                compare_blind_policies(quiet, lambda: lambda view: invalid)

    def test_push_controls_isolate_requested_and_declined_reminders(self):
        from models.manager.rl.blind_policy_eval import push_contrast_scenarios

        suite = push_contrast_scenarios()
        self.assertEqual(len(suite), 12)
        self.assertEqual({t.locale for (t,) in suite}, {"ja", "en", "es", "fr", "de", "ko"})
        for (ask,), (decline,) in zip(suite[::2], suite[1::2]):
            with self.subTest(locale=ask.locale):
                self.assertEqual((ask.locale, ask.surface, ask.pause_ms),
                                 (decline.locale, "push", decline.pause_ms))
                self.assertEqual(decline.surface, "push")
                self.assertNotEqual(ask.user_utterance, decline.user_utterance)
                self.assertTrue(ask.needs_intervention and decline.restraint_required)
                result = compare_blind_policies(speak, quiet, [[ask], [decline]])
                for arm, errors in (("baseline", (1, 0)), ("candidate", (0, 1))):
                    score = result[arm]
                    self.assertEqual((score["false_interrupts"], score["missed_helps"]), errors)
