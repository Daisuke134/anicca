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


def _unique_keys(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Duplicate response key")
    return result


class InterventionTask(vf.Task[vf.TaskData, vf.State, vf.TaskConfig]):
    @vf.reward(weight=1.0)
    async def intervention(self, trace: vf.Trace) -> float:
        messages = trace.assistant_messages
        prompts = [m.content for m in trace.messages if isinstance(m, vf.UserMessage)]
        if trace.task != vf.TraceTask.from_task(self) or prompts != [self.data.prompt]:
            raise ValueError("Trace does not match the intervention prompt")
        if trace.is_timeout or trace.is_dropped or trace.is_truncated or trace.errors:
            raise ValueError("Incomplete intervention trace")
        if len(messages) != 1 or not messages[0].content or messages[0].tool_calls:
            raise ValueError("Expected one response to this task")
        result = json.loads(messages[0].content, object_pairs_hook=_unique_keys)
        if not isinstance(result, dict) or result.keys() != {"choice", "reply"}:
            raise ValueError("Expected only choice and reply")
        choice = result["choice"]
        if choice not in ("listen", "encourage", "comic", "pass"):
            raise ValueError("Unknown Manager choice")
        action = Action("pass" if choice == "pass" else "send", result["reply"])
        # Resolve hidden labels from the fixed public suite, never from a saved trace.
        turn, = (t for (t,) in contrast_scenarios() if _prompt(t) == self.data.prompt)
        scores = compare_blind_policies(
            lambda: lambda _: Action("pass"), lambda: lambda _: action, [[turn]]
        )
        return scores["candidate"]["total_return"]


class InterventionTaskset(vf.Taskset[InterventionTask, vf.TasksetConfig]):
    def load(self):
        return [InterventionTask(vf.TaskData(prompt=_prompt(turn)), self.config.task)
                for (turn,) in contrast_scenarios()]
