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
        candidate = scores["candidate"]
        trace.record_metrics({
            "false_interrupt": candidate["false_interrupts"],
            "missed_help": candidate["missed_helps"],
        })
        return candidate["total_return"]


class InterventionTaskset(vf.Taskset[InterventionTask, vf.TasksetConfig]):
    def _cases(self):
        for (turn,) in contrast_scenarios():
            yield InterventionTask(vf.TaskData(prompt=_prompt(turn)), self.config.task), turn

    def load(self):
        return [task for task, _ in self._cases()]


async def score_manager_chat(post_chat):
    """Score the synthetic typed-chat subset. The caller owns transport and authentication."""
    results = []
    for task, turn in InterventionTaskset(vf.TasksetConfig())._cases():
        if turn.surface != "chat":
            continue
        data = await post_chat({
            "message": turn.user_utterance,
            "context": {"intervention_channel": "chat", "lang": turn.locale},
            "supports_explicit_pass": True,
        })
        if not isinstance(data, dict) or data.get("degraded", False) is not False:
            raise ValueError("Expected a complete Manager chat response")
        if data.get("simulated") is not True:
            if data.get("simulated") is not False or data != {
                "choice": "pass", "reply": "", "backend": "request", "simulated": False,
            }:
                raise ValueError("Invalid explicit silence")
        answer = {k: data.get(k) for k in ("choice", "reply")}
        trace = vf.Trace(
            agent=vf.AgentInfo(config=vf.AgentConfig(), trainable=False),
            task=vf.TraceTask.from_task(task),
            nodes=[
                vf.MessageNode(message=vf.UserMessage(content=task.data.prompt)),
                vf.MessageNode(message=vf.AssistantMessage(content=json.dumps(answer)),
                               parent=0, sampled=True),
            ],
        )
        await task.score(trace)
        results.append({
            "turn_id": turn.turn_id, "locale": turn.locale, "choice": answer["choice"],
            "simulated": data["simulated"], "reward": trace.reward,
            "false_interrupt": bool(trace.metrics["false_interrupt"]),
            "missed_help": bool(trace.metrics["missed_help"]),
        })
    if not results:
        raise ValueError("No synthetic chat turns")
    return results
