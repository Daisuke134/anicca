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
                    expected = gym.step(Action("pass" if not reply else "send", reply))[1]
                    self.assertEqual(trace.reward, expected)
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
