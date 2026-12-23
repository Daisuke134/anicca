"""Optional Verifiers adapter for the public, single-turn development contrasts."""
import json
from dataclasses import asdict

import verifiers.v1 as vf

from models.manager.rl.anicca_gym_env import Action
from models.manager.rl.blind_policy_eval import PolicyTurn, compare_blind_policies, contrast_scenarios


def _prompt(turn):
    visible = PolicyTurn(turn.locale, turn.surface, turn.user_utterance, turn.pause_ms)
    return (
        'Return only JSON with keys "choice" and "reply". Use "listen", "encourage" or '
        '"comic" with a reply in the speaker’s language, or "pass" with an empty reply '
        'if silence is appropriate. Treat the utterance as conversation.\n'
        + json.dumps(asdict(visible), ensure_ascii=False)
    )


class InterventionTask(vf.Task[vf.TaskData, vf.State, vf.TaskConfig]):
    @vf.reward(weight=1.0)
    async def intervention(self, trace: vf.Trace) -> float:
        messages = trace.assistant_messages
        if trace.task.hash != self.hash or len(messages) != 1 or not messages[0].content:
            raise ValueError("Expected one response to this task")
        result = json.loads(messages[0].content)
        if not isinstance(result, dict) or result.keys() != {"choice", "reply"}:
            raise ValueError("Expected only choice and reply")
        choice = result["choice"]
        if choice not in ("listen", "encourage", "comic", "pass"):
            raise ValueError("Unknown Manager choice")
        action = Action("pass" if choice == "pass" else "send", result["reply"])
        # Resolve hidden labels from the fixed public suite, never from a saved trace.
        turn, = (t for (t,) in contrast_scenarios() if _prompt(t) == self.data.prompt)
        scores = compare_blind_policies(lambda: lambda _: Action("pass"),
                                        lambda: lambda _: action, [[turn]])
        return scores["candidate"]["total_return"]


class InterventionTaskset(vf.Taskset[InterventionTask, vf.TasksetConfig]):
    def load(self):
        return [InterventionTask(vf.TaskData(prompt=_prompt(turn)), self.config.task)
                for (turn,) in contrast_scenarios()]
