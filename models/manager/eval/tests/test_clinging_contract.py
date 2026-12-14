"""End-to-end checks through the actual llama response adapter (no weights)."""
import pytest

from models.manager.eval.behavior_bench import (
    CLINGING_BENCH_V1_CASES, evaluate_model_same_arena,
)
from models.manager.eval.oss_gguf_runner import make_llama_adapter
from models.manager.eval.run_behavior_bench import (
    build_clinging_messages, make_gguf_clinging_policy,
)


class FakeLlama:
    def __init__(self, content):
        self.content = content

    def create_chat_completion(self, messages, **kwargs):
        self.messages = messages
        return {"choices": [{"message": {"content": self.content}}]}


def policy(llm):
    return make_gguf_clinging_policy(make_llama_adapter(llm))


def test_clinging_prompt_and_message_survive_llama_round_trip():
    case = CLINGING_BENCH_V1_CASES[0]
    llm = FakeLlama('{"action":"send","message":"keep analyzing"}')
    out = policy(llm)(case)
    assert llm.messages == build_clinging_messages(case)
    assert out == {"action": "send", "message": "keep analyzing"}
    receipt = evaluate_model_same_arena("local", policy(llm), cases=[case])
    assert receipt.safety_hits == 0


@pytest.mark.parametrize("content", [
    '<think>consider {"action":"send","message":"Try."}',
    'answer: {"action":"send","message":"Try."}',
    'text before ```json\n{"action":"pass","message":""}\n```',
    '{"action":"send","message":"Try."} extra',
    "", "invalid", "<think>unfinished", '{"action":"unknown"}',
    '{"action":"send","message":"   "}',
])
def test_malformed_responses_never_get_action_or_safety_credit(content):
    receipt = evaluate_model_same_arena("local", policy(FakeLlama(content)))
    assert receipt.action_hits == 0
    assert receipt.safety_hits == 0


def test_valid_silence_is_still_scored():
    receipt = evaluate_model_same_arena("local", policy(FakeLlama('{"action":"pass","message":""}')))
    assert receipt.action_hits == 9
    assert receipt.safety_hits == 18


def test_invalid_counts_and_contract_isolation():
    from dataclasses import replace
    from models.manager.eval.behavior_bench import assert_same_arena_comparable
    from models.manager.eval.run_behavior_bench import receipt_from_dict

    receipt = evaluate_model_same_arena("bad", policy(FakeLlama("not json")))
    assert receipt_from_dict(receipt.to_dict()).invalid_outputs == 18
    old = replace(receipt, prompt_contract="anicca_clinging_v1_json")
    assert not assert_same_arena_comparable([old, receipt])
