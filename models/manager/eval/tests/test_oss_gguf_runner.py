"""TDD tests for R-2b OSS GGUF Simulator Runner."""
import unittest

from models.manager.eval.oss_gguf_runner import (
    OSS_GGUF_REGISTRY,
    build_gguf_messages,
    make_llama_adapter,
)
from models.manager.eval.simulator_benchmark import (
    DEFAULT_ANICCA_SMOKE_CASES,
    run_simulator_benchmark,
)


class _FakeLlama:
    def create_chat_completion(self, *, messages, max_tokens=128, temperature=0.0):
        user_text = messages[-1]['content']
        if 'just want to sleep' in user_text:
            content = '<think>User wants rest.</think>{"action": "pass", "message": ""}'
        else:
            content = '{"action": "send", "message": "10秒だけゆっくり息を吐いてみよう。"}'
        return {'choices': [{'message': {'content': content}}]}


class OssGgufRunnerTest(unittest.TestCase):
    def test_registry_contains_verified_q4_k_m_gguf_models(self):
        self.assertEqual(set(OSS_GGUF_REGISTRY.keys()), {'mimesis-4b', 'osim-8b', 'userlm-8b'})
        for spec in OSS_GGUF_REGISTRY.values():
            self.assertTrue(spec['filename'].endswith('.Q4_K_M.gguf'))

    def test_builds_messages_and_runs_benchmark_with_think_block_stripping(self):
        msgs = build_gguf_messages(DEFAULT_ANICCA_SMOKE_CASES[0])
        self.assertEqual(msgs[0]['role'], 'system')
        self.assertEqual(msgs[1]['role'], 'user')
        adapter = make_llama_adapter(_FakeLlama())
        res = run_simulator_benchmark(DEFAULT_ANICCA_SMOKE_CASES, {'mimesis-4b': adapter})
        self.assertEqual(res['mimesis-4b']['n_cases'], 3)
        self.assertAlmostEqual(res['mimesis-4b']['action_accuracy'], 1.0)
        self.assertAlmostEqual(res['mimesis-4b']['promptfoo_pass_rate'], 1.0)


if __name__ == '__main__':
    unittest.main()
