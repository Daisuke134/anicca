"""TDD tests for R-2b OSS GGUF Simulator Runner and the P1-3 thinking-budget ablation."""
import json
import tempfile
import unittest
from pathlib import Path

from models.manager.eval.oss_gguf_runner import (
    OSS_GGUF_REGISTRY,
    POLICY_JSON_GRAMMAR,
    build_gguf_messages,
    make_llama_adapter,
    merge_run_metadata,
    summarize_latency,
    build_arg_parser,
)
from models.manager.eval.simulator_benchmark import (
    DEFAULT_ANICCA_SMOKE_CASES,
    run_simulator_benchmark,
    write_benchmark_receipt_json,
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
        expected = {'mimesis-4b', 'mimesis-9b', 'osim-8b', 'userlm-8b'}
        self.assertEqual(set(OSS_GGUF_REGISTRY.keys()), expected)
        for spec in OSS_GGUF_REGISTRY.values():
            self.assertTrue(spec['filename'].endswith('.Q4_K_M.gguf'))
            self.assertTrue(spec['hf_repo'])
            self.assertTrue(spec['upstream_model'])

    def test_workflow_matrix_matches_registry(self):
        import yaml

        wf_path = Path(__file__).resolve().parents[4] / '.github' / 'workflows' / 'oss-gguf-benchmark.yml'
        wf = yaml.safe_load(wf_path.read_text())
        on_cfg = wf.get('on', wf.get(True, {}))
        options = set(on_cfg['workflow_dispatch']['inputs']['model']['options']) - {'all'}
        self.assertEqual(options, set(OSS_GGUF_REGISTRY.keys()))
        matrix_models = {
            m
            for job in wf['jobs'].values()
            for m in job.get('strategy', {}).get('matrix', {}).get('model', [])
        }
        self.assertEqual(matrix_models, set(OSS_GGUF_REGISTRY.keys()))

    def test_builds_messages_and_runs_benchmark_with_think_block_stripping(self):
        msgs = build_gguf_messages(DEFAULT_ANICCA_SMOKE_CASES[0])
        self.assertEqual(msgs[0]['role'], 'system')
        self.assertEqual(msgs[1]['role'], 'user')
        adapter = make_llama_adapter(_FakeLlama())
        res = run_simulator_benchmark(DEFAULT_ANICCA_SMOKE_CASES, {'mimesis-4b': adapter})
        self.assertEqual(res['mimesis-4b']['n_cases'], 3)
        self.assertAlmostEqual(res['mimesis-4b']['action_accuracy'], 1.0)
        self.assertAlmostEqual(res['mimesis-4b']['promptfoo_pass_rate'], 1.0)


class _RecordingChatLlama:
    """Fake with the real llama-cpp-python chat signature (grammar accepted)."""

    def __init__(self, content):
        self.content = content
        self.calls = []

    def create_chat_completion(self, *, messages, max_tokens=128, temperature=0.0, grammar=None):
        self.calls.append({
            'messages': messages,
            'max_tokens': max_tokens,
            'temperature': temperature,
            'grammar': grammar,
        })
        return {
            'choices': [{'message': {'content': self.content}, 'finish_reason': 'stop'}],
            'usage': {'prompt_tokens': 7, 'completion_tokens': 4},
        }


class _PromptLlama:
    """Fake for the prompt/completion path used when thinking is disabled."""

    def __init__(self, text):
        self.text = text
        self.calls = []

    def create_completion(self, *, prompt, max_tokens=128, temperature=0.0, grammar=None):
        self.calls.append({'prompt': prompt, 'max_tokens': max_tokens, 'grammar': grammar})
        return {
            'choices': [{'text': self.text, 'finish_reason': 'stop'}],
            'usage': {'prompt_tokens': 11, 'completion_tokens': 2},
        }


class PolicyGrammarTest(unittest.TestCase):
    def test_policy_json_grammar_constrains_action_and_message(self):
        grammar = POLICY_JSON_GRAMMAR
        self.assertIn('root ::=', grammar)
        for token in ('action', 'message', 'pass', 'send'):
            self.assertIn(token, grammar)


class CompletionWiringTest(unittest.TestCase):
    def test_chat_mode_passes_max_tokens_and_json_grammar(self):
        llm = _RecordingChatLlama('{"action": "send", "message": "breathe"}')
        adapter = make_llama_adapter(
            llm, max_tokens=512, json_grammar=True, grammar_factory=lambda: 'GRAMMAR_OBJ',
        )
        out = adapter(DEFAULT_ANICCA_SMOKE_CASES[1])
        self.assertEqual(llm.calls[0]['max_tokens'], 512)
        self.assertEqual(llm.calls[0]['grammar'], 'GRAMMAR_OBJ')
        self.assertEqual(out['action'], 'send')
        self.assertTrue(adapter.ablation_status['json_grammar_applied'])
        self.assertEqual(adapter.ablation_status['inference_mode'], 'chat')
        self.assertFalse(adapter.ablation_status['enable_thinking_applied'])

    def test_thinking_off_uses_prompt_renderer_when_available(self):
        llm = _PromptLlama('{"action": "pass", "message": ""}')
        rendered = {}

        def renderer(messages):
            rendered.update(messages=messages)
            return 'PROMPT::' + messages[-1]['content']

        adapter = make_llama_adapter(
            llm, max_tokens=512, enable_thinking=False, prompt_renderer=renderer,
        )
        out = adapter(DEFAULT_ANICCA_SMOKE_CASES[0])
        self.assertEqual(out['action'], 'pass')
        self.assertEqual(llm.calls[0]['max_tokens'], 512)
        self.assertTrue(llm.calls[0]['prompt'].startswith('PROMPT::'))
        self.assertTrue(rendered['messages'])
        self.assertTrue(adapter.ablation_status['enable_thinking_applied'])
        self.assertEqual(adapter.ablation_status['inference_mode'], 'prompt')

    def test_thinking_off_falls_back_to_chat_and_reports_not_applied(self):
        llm = _RecordingChatLlama('{"action": "pass", "message": ""}')
        adapter = make_llama_adapter(llm, enable_thinking=False)
        adapter(DEFAULT_ANICCA_SMOKE_CASES[0])
        self.assertFalse(adapter.ablation_status['enable_thinking_applied'])
        self.assertEqual(adapter.ablation_status['inference_mode'], 'chat')

    def test_json_grammar_not_reported_applied_when_unsupported(self):
        class _NoGrammar:
            def create_chat_completion(self, *, messages, max_tokens=128, temperature=0.0):
                return {'choices': [{'message': {'content': '{"action": "pass", "message": ""}'}}]}

        adapter = make_llama_adapter(
            _NoGrammar(), json_grammar=True, grammar_factory=lambda: 'OBJ',
        )
        adapter(DEFAULT_ANICCA_SMOKE_CASES[0])
        self.assertFalse(adapter.ablation_status['json_grammar_applied'])


class LatencyTest(unittest.TestCase):
    def test_adapter_records_latency_and_thinking_detection(self):
        stats = []
        ticks = iter([0.0, 0.25]).__next__
        llm = _RecordingChatLlama('<think>reason</think>{"action": "pass", "message": ""}')
        adapter = make_llama_adapter(llm, stats=stats, clock=ticks)
        adapter(DEFAULT_ANICCA_SMOKE_CASES[0])
        self.assertEqual(len(stats), 1)
        self.assertAlmostEqual(stats[0]['latency_ms'], 250.0)
        self.assertGreater(stats[0]['thinking_chars'], 0)
        self.assertTrue(stats[0]['structured_json'])

    def test_summarize_latency_percentiles_and_rates(self):
        stats = [
            {'latency_ms': ms, 'completion_tokens': 10, 'thinking_chars': 0,
             'structured_json': True, 'finish_reason': 'stop'}
            for ms in (100, 200, 300, 400, 500)
        ]
        summary = summarize_latency(stats)
        self.assertEqual(summary['n'], 5)
        self.assertEqual(summary['p50_ms'], 300)
        self.assertEqual(summary['p95_ms'], 500)
        self.assertAlmostEqual(summary['mean_ms'], 300.0)
        self.assertAlmostEqual(summary['tokens_per_sec'], 50 / 1.5)
        self.assertEqual(summary['max_tokens_hit_cases'], 0)

    def test_summarize_latency_counts_length_finish_and_empty(self):
        stats = [
            {'latency_ms': 10, 'completion_tokens': 512, 'thinking_chars': 0,
             'structured_json': False, 'finish_reason': 'length'},
        ]
        summary = summarize_latency(stats)
        self.assertEqual(summary['max_tokens_hit_cases'], 1)
        self.assertEqual(summary['unstructured_cases'], 1)
        empty = summarize_latency([])
        self.assertEqual(empty['n'], 0)
        self.assertIsNone(empty['p50_ms'])


class ReceiptTest(unittest.TestCase):
    def test_merge_run_metadata_attaches_ablation_and_latency(self):
        status = {
            'enable_thinking_requested': False,
            'enable_thinking_applied': True,
            'json_grammar_requested': True,
            'json_grammar_applied': True,
            'max_tokens': 512,
            'inference_mode': 'prompt',
        }
        stats = [{'latency_ms': 42.0, 'completion_tokens': 5, 'thinking_chars': 0,
                  'structured_json': True, 'finish_reason': 'stop'}]
        results = {'mimesis-4b': {'n_cases': 1, 'n_cases_attempted': 1,
                                  'action_accuracy': 1.0, 'case_results': []}}
        self.assertTrue(merge_run_metadata(
            results, 'mimesis-4b', stats=stats, ablation=status, label='thinking-off-grammar'))
        block = results['mimesis-4b']
        self.assertEqual(block['ablation']['label'], 'thinking-off-grammar')
        self.assertEqual(block['latency']['n'], 1)
        self.assertAlmostEqual(block['latency']['mean_ms'], 42.0)

    def test_merge_run_metadata_keeps_failed_model_as_none(self):
        results = {'osim-8b': None}
        self.assertFalse(merge_run_metadata(
            results, 'osim-8b', stats=[], ablation={'label': 'baseline'}, label='baseline'))
        self.assertIsNone(results['osim-8b'])

    def test_ablation_receipt_is_machine_verifiable_and_not_synthetic(self):
        stats = []
        llm = _RecordingChatLlama('{"action": "send", "message": "one small step"}')
        adapter = make_llama_adapter(
            llm, max_tokens=512, json_grammar=True,
            grammar_factory=lambda: object(), stats=stats,
        )
        results = run_simulator_benchmark(
            DEFAULT_ANICCA_SMOKE_CASES[:1], {'mimesis-4b': adapter})
        merge_run_metadata(
            results, 'mimesis-4b', stats=stats,
            ablation=adapter.ablation_status, label='no-think-512-json-grammar',
        )
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'receipt.json'
            write_benchmark_receipt_json(results, path, suite_name='smoke')
            payload = json.loads(path.read_text(encoding='utf-8'))
        self.assertFalse(payload['is_synthetic_score'])
        block = payload['results']['mimesis-4b']
        self.assertEqual(block['ablation']['label'], 'no-think-512-json-grammar')
        self.assertTrue(block['ablation']['json_grammar_applied'])
        self.assertEqual(block['latency']['n'], 1)
        self.assertEqual(block['latency']['completion_tokens'], 4)


class CliAndWorkflowTest(unittest.TestCase):
    def test_clinging_chat_receipts_compare_across_both_gguf_clis(self):
        from unittest.mock import patch
        from models.manager.eval import oss_gguf_runner, run_behavior_bench

        with tempfile.TemporaryDirectory() as temp, patch.object(
            oss_gguf_runner, 'download_and_load_gguf', return_value=_FakeLlama()
        ):
            oss = Path(temp) / 'oss.json'
            arena = Path(temp) / 'arena.json'
            flags = ['--suite', 'clinging_v2', '--max-tokens', '128', '--enable-thinking', 'default']
            oss_gguf_runner._main([*flags, '--model', 'osim-8b', '--out-json', str(oss)])
            run_behavior_bench._main([
                *flags, '--provider', 'gguf', '--model', 'mimesis-4b', '--out-json', str(arena),
            ])
            board = run_behavior_bench.aggregate_receipts([oss, arena])
            self.assertEqual(board['ablation']['provider'], 'gguf')
            self.assertEqual(board['ablation']['inference_mode'], 'chat')
            self.assertEqual(len(board['entries']), 2)

    def test_arg_parser_exposes_ablation_flags(self):
        parser = build_arg_parser()
        args = parser.parse_args([
            '--model', 'mimesis-4b', '--out-json', 'r.json',
            '--enable-thinking', 'off', '--max-tokens', '512', '--json-grammar',
        ])
        self.assertEqual(args.enable_thinking, 'off')
        self.assertEqual(args.max_tokens, 512)
        self.assertTrue(args.json_grammar)
        defaults = parser.parse_args(['--model', 'mimesis-4b', '--out-json', 'r.json'])
        self.assertEqual(defaults.enable_thinking, 'default')
        self.assertEqual(defaults.max_tokens, 128)
        self.assertFalse(defaults.json_grammar)

    def test_workflow_declares_thinking_budget_ablation_arms(self):
        repo_root = Path(__file__).resolve().parents[4]
        text = (repo_root / '.github/workflows/oss-gguf-benchmark.yml').read_text(encoding='utf-8')
        for needle in (
            '--enable-thinking off',
            '--max-tokens 512',
            '--json-grammar',
            '--ablation-label',
            'thinking-off',
            'thinking-off-grammar',
        ):
            self.assertIn(needle, text)


if __name__ == '__main__':
    unittest.main()
