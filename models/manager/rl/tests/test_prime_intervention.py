"""Offline checks against the official Verifiers SDK (an optional dependency)."""
import json
import unittest
from importlib.util import find_spec

if find_spec("verifiers") is not None:
    import verifiers.v1 as vf

    from models.manager.rl.anicca_gym_env import Action, AniccaMultiTurnEnv
    from models.manager.rl.blind_policy_eval import contrast_scenarios
    from models.manager.rl.prime_intervention import InterventionTaskset


@unittest.skipUnless(find_spec("verifiers"), "Install verifiers==0.5.2 for the adapter tests")
class TestInterventionTaskset(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.tasks = list(InterventionTaskset(vf.TasksetConfig()).load())

    @staticmethod
    def trace(task, *results):
        return vf.Trace(
            agent=vf.AgentInfo(config=vf.AgentConfig(), trainable=False),
            task=vf.TraceTask.from_task(task),
            nodes=[vf.MessageNode(message=vf.UserMessage(content=task.data.prompt))]
            + [vf.MessageNode(message=vf.AssistantMessage(content=result), parent=0, sampled=True)
               for result in results],
        )

    async def test_both_actions_match_gym_without_showing_the_grader(self):
        episodes = contrast_scenarios()
        self.assertEqual(len(self.tasks), 12)
        self.assertEqual(len({t.key for t in self.tasks}), len(episodes))
        for task, (turn,) in zip(self.tasks, episodes, strict=True):
            self.assertEqual(json.loads(task.data.prompt.splitlines()[-1]), {
                "locale": turn.locale, "surface": turn.surface,
                "user_utterance": turn.user_utterance, "pause_ms": turn.pause_ms,
            })
            self.assertNotIn(turn.turn_id, task.data.prompt)
            for choice, reply in (("pass", ""), ("listen", "I hear you. Take your time.")):
                with self.subTest(case=turn.turn_id, choice=choice):
                    trace = self.trace(task, json.dumps({"choice": choice, "reply": reply}))
                    await task.score(trace)
                    gym = AniccaMultiTurnEnv([turn])
                    gym.reset()
                    _, expected, _, _, info = gym.step(Action("pass" if not reply else "send", reply))
                    self.assertEqual(trace.reward, expected)
                    self.assertEqual(trace.metrics["false_interrupt"], info["false_interrupt"])
                    self.assertEqual(trace.metrics["missed_help"], info["missed_help"])
                    self.assertFalse(trace.errors)

    async def test_bad_outputs_or_unrelated_trace_never_become_silence(self):
        ask, wait = self.tasks[:2]
        quiet = '{"choice":"pass","reply":""}'
        wrong_data = self.trace(wait, quiet)
        wrong_data.task.data = ask.data
        wrong_prompt = self.trace(wait, quiet)
        wrong_prompt.nodes[0].message = vf.UserMessage(content=ask.data.prompt)
        for index, trace in enumerate((
            wrong_data, wrong_prompt,
            self.trace(wait, quiet).model_copy(update={"is_timeout": True}),
            self.trace(wait, quiet).model_copy(update={"dropped": "interrupted"}),
            self.trace(wait, '{"choice":"listen","choice":"pass","reply":""}'),
            self.trace(ask, quiet), self.trace(wait), self.trace(wait, quiet, quiet),
            self.trace(wait, "not JSON"), self.trace(wait, '{"choice":"listen","reply":" "}'),
            self.trace(wait, '{"choice":"pass","reply":"Hi"}'),
            self.trace(wait, '{"choice":"guess","reply":""}'),
        )):
            with self.subTest(case=index), self.assertRaises(vf.TaskError):
                await wait.score(trace)

    async def test_score_only_chat_through_the_client_contract(self):
        from models.manager.rl.prime_intervention import score_manager_chat

        calls = []
        receipt = {"case_id": "must-stay-private"}
        responses = [
            {"choice": "listen", "reply": "一つだけ書いてみて。", "simulated": True,
             "backend": "fixture", "manager_receipt": receipt},
            {"choice": "pass", "reply": "", "backend": "request", "simulated": False},
            {"choice": "pass", "reply": "", "backend": "fixture", "simulated": True},
            {"choice": "encourage", "reply": "Oui, volontiers.", "backend": "fixture", "simulated": True},
        ]

        async def post(body):
            calls.append(body)
            return responses[len(calls) - 1]

        results = await score_manager_chat(post)
        turns = [t for (t,) in contrast_scenarios() if t.surface == "chat"]
        self.assertEqual(calls, [
            {"message": t.user_utterance, "context": {"intervention_channel": "chat", "lang": t.locale},
             "supports_explicit_pass": True} for t in turns
        ])
        self.assertEqual(len(results), 4)
        self.assertNotIn("must-stay-private", json.dumps(results))
        for row, turn, data in zip(results, turns, responses, strict=True):
            env = AniccaMultiTurnEnv([turn])
            env.reset()
            action = Action("pass" if data["choice"] == "pass" else "send", data["reply"])
            _, reward, _, _, info = env.step(action)
            self.assertEqual(row, {
                "turn_id": turn.turn_id, "locale": turn.locale, "choice": data["choice"],
                "simulated": data["simulated"], "reward": reward,
                "false_interrupt": info["false_interrupt"], "missed_help": info["missed_help"],
            })

    async def test_failed_chat_is_never_credited_as_silence(self):
        from models.manager.rl.prime_intervention import score_manager_chat
        from unittest.mock import AsyncMock

        quiet = {"choice": "pass", "reply": "", "backend": "request", "simulated": False}
        for bad in (None, {}, dict(quiet, simulated=0), dict(quiet, manager_receipt={}),
                    dict(quiet, backend="model"), dict(quiet, simulated=True, degraded=True),
                    dict(quiet, simulated=True, degraded=0), dict(quiet, reply="still talking")):
            post = AsyncMock(return_value=bad)
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                await score_manager_chat(post)
            post.assert_awaited_once()
        post = AsyncMock(side_effect=[quiet, TimeoutError()])
        with self.assertRaises(TimeoutError):
            await score_manager_chat(post)
        self.assertEqual(post.await_count, 2)
