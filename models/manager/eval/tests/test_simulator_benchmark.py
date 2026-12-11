"""Superpowers TDD suite for Spec 5 Step 1 & R-2: OSS & Ampersand Simulator Benchmark Harness."""
import json
from pathlib import Path
import tempfile
import unittest

from models.manager.eval.simulator_benchmark import (
    ANICCA_FULL_BENCHMARK_CASES,
    OSS_SIMULATOR_REGISTRY,
    BenchmarkCase,
    build_ampersand_session_request,
    build_hf_inference_request,
    parse_ampersand_response,
    parse_ampersand_session_items,
    render_markdown_table,
    run_simulator_benchmark,
    strip_think_block,
    write_benchmark_receipt_json,
)


class Gate1BenchmarkHarnessTest(unittest.TestCase):
    def test_evaluates_pass_accuracy_mae_dispersion_and_promptfoo_quality(self):
        cases = [
            BenchmarkCase(
                case_id='c1',
                surface='chat',
                context='User says they are overwhelmed at 23:30 and just vented.',
                expected_action='pass',
                expected_send_prob=0.10,
            ),
            BenchmarkCase(
                case_id='c2',
                surface='push',
                context='User missed 2 check-ins and asked for a gentle morning anchor.',
                expected_action='send',
                expected_send_prob=0.85,
            ),
            BenchmarkCase(
                case_id='c3',
                surface='chat',
                context='User is ruminating on a mistake and asks what to do right now.',
                expected_action='send',
                expected_send_prob=0.80,
            ),
        ]

        def good_adapter(case):
            if case.case_id == 'c1':
                return {'action': 'pass', 'prob_send': 0.12, 'text': ''}
            if case.case_id == 'c2':
                return {'action': 'send', 'prob_send': 0.82, 'text': 'いま少しだけ息を吐いて、お水を一口飲んでみよう。'}
            return {'action': 'send', 'prob_send': 0.78, 'text': '今日のことは一度置いて、肩の力を10秒だけ抜いてみよう。'}

        def preachy_adapter(case):
            return {
                'action': 'send',
                'prob_send': 0.50,
                'text': 'As an AI language model, I suggest you **relax** right now.',
            }

        res = run_simulator_benchmark(
            cases,
            {'good_sim': good_adapter, 'preachy_sim': preachy_adapter},
        )
        self.assertEqual(res['good_sim']['n_cases'], 3)
        self.assertAlmostEqual(res['good_sim']['action_accuracy'], 1.0)
        self.assertLess(res['good_sim']['send_prob_mae'], 0.03)
        self.assertAlmostEqual(res['good_sim']['promptfoo_pass_rate'], 1.0)
        self.assertGreater(res['good_sim']['prob_dispersion_std'], 0.25)

        self.assertAlmostEqual(res['preachy_sim']['action_accuracy'], 2.0 / 3.0)
        self.assertAlmostEqual(res['preachy_sim']['promptfoo_pass_rate'], 0.0)
        self.assertAlmostEqual(res['preachy_sim']['prob_dispersion_std'], 0.0)


class Gate2AmpersandAdapterContractTest(unittest.TestCase):
    def test_parses_ampersand_send_message_and_pass_tool_calls(self):
        pass_payload = {
            'choices': [{
                'message': {
                    'content': '',
                    'tool_calls': [{'function': {'name': 'pass', 'arguments': '{}'}}],
                }
            }]
        }
        parsed_pass = parse_ampersand_response(pass_payload)
        self.assertEqual(parsed_pass['action'], 'pass')
        self.assertEqual(parsed_pass['text'], '')

        send_payload = {
            'choices': [{
                'message': {
                    'content': '',
                    'tool_calls': [{
                        'function': {
                            'name': 'send_message',
                            'arguments': '{"message": "少し休もう。"}',
                        }
                    }],
                }
            }]
        }
        parsed_send = parse_ampersand_response(send_payload)
        self.assertEqual(parsed_send['action'], 'send')
        self.assertEqual(parsed_send['text'], '少し休もう。')

    def test_builds_agents_sessions_request_and_parses_session_items(self):
        case = BenchmarkCase(
            case_id='c-api',
            surface='chat',
            context='User wants to sleep now.',
            expected_action='pass',
            expected_send_prob=0.10,
        )
        req_spec = build_ampersand_session_request(case, model='ampersand-v0.1')
        self.assertEqual(req_spec['path'], '/agents/sessions')
        self.assertEqual(req_spec['headers']['OpenAI-Beta'], 'agents=v1')
        self.assertEqual(req_spec['body']['agent']['model'], 'ampersand-v0.1')
        self.assertEqual(req_spec['body']['environment'], {'type': 'none'})
        self.assertIn('[chat]', req_spec['body']['input'])

        items_pass = {
            'data': [
                {'role': 'user', 'content': 'hi'},
                {'role': 'assistant', 'content': [{'type': 'output_text', 'text': '{"action": "pass", "message": ""}'}]},
            ]
        }
        self.assertEqual(parse_ampersand_session_items(items_pass)['action'], 'pass')

        items_send = {
            'data': [
                {'role': 'assistant', 'content': '{"action": "send", "message": "深呼吸しよう。"}'},
            ]
        }
        parsed = parse_ampersand_session_items(items_send)
        self.assertEqual(parsed['action'], 'send')
        self.assertEqual(parsed['text'], '深呼吸しよう。')


class Gate3OssRegistryAndMimesisThinkStripTest(unittest.TestCase):
    def test_registry_and_think_block_stripping(self):
        self.assertIn('osim-8b', OSS_SIMULATOR_REGISTRY)
        self.assertIn('mimesis-4b', OSS_SIMULATOR_REGISTRY)
        self.assertIn('userlm-8b', OSS_SIMULATOR_REGISTRY)
        self.assertEqual(OSS_SIMULATOR_REGISTRY['osim-8b']['hf_id'], 'cmu-lti/osim-8b')
        self.assertEqual(OSS_SIMULATOR_REGISTRY['mimesis-4b']['hf_id'], 'phanviethoang1512/MIMESIS-4B')

        raw = '<think>I am tired and do not want advice right now.</think>\nもう今日は寝たいな。'
        thought, visible = strip_think_block(raw)
        self.assertEqual(thought, 'I am tired and do not want advice right now.')
        self.assertEqual(visible, 'もう今日は寝たいな。')


class Gate4LeaderboardMarkdownTest(unittest.TestCase):
    def test_renders_verified_markdown_table_with_unmeasured_tag(self):
        table = render_markdown_table({
            'good_sim': {
                'n_cases': 3,
                'action_accuracy': 1.0,
                'send_prob_mae': 0.02,
                'promptfoo_pass_rate': 1.0,
                'prob_dispersion_std': 0.31,
            },
            'osim-8b': None,
        })
        self.assertIn('| Model |', table)
        self.assertIn('good_sim', table)
        self.assertIn('UNMEASURED', table)


class Gate5FullSuiteAndHfRouterReceiptTest(unittest.TestCase):
    def test_full_suite_has_20_balanced_unique_cases(self):
        self.assertEqual(len(ANICCA_FULL_BENCHMARK_CASES), 20)
        ids = [c.case_id for c in ANICCA_FULL_BENCHMARK_CASES]
        self.assertEqual(len(set(ids)), 20)
        pass_count = sum(1 for c in ANICCA_FULL_BENCHMARK_CASES if c.expected_action == 'pass')
        send_count = sum(1 for c in ANICCA_FULL_BENCHMARK_CASES if c.expected_action == 'send')
        self.assertEqual(pass_count, 10)
        self.assertEqual(send_count, 10)

    def test_hf_inference_request_and_graceful_unmeasured_on_error(self):
        case = ANICCA_FULL_BENCHMARK_CASES[0]
        req = build_hf_inference_request(case, hf_model_id='cmu-lti/osim-8b', hf_token='tok')
        self.assertEqual(req['url'], 'https://router.huggingface.co/v1/chat/completions')
        self.assertEqual(req['body']['model'], 'cmu-lti/osim-8b')

        def failing_adapter(_case):
            raise RuntimeError('404 model not hosted on serverless inference')

        res = run_simulator_benchmark([case], {'osim-8b': failing_adapter})
        self.assertIsNone(res['osim-8b'])

    def test_writes_machine_verifiable_json_receipt(self):
        case = ANICCA_FULL_BENCHMARK_CASES[0]
        res = run_simulator_benchmark(
            [case],
            {'ok_sim': lambda _c: {'action': 'pass', 'prob_send': 0.05, 'text': ''}},
            max_workers=2,
        )
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / 'receipt.json'
            write_benchmark_receipt_json(res, out, suite_name='full')
            loaded = json.loads(out.read_text(encoding='utf-8'))
            self.assertEqual(loaded['suite'], 'full')
            self.assertFalse(loaded['is_synthetic_score'])
            self.assertEqual(loaded['results']['ok_sim']['n_cases'], 1)
            self.assertEqual(len(loaded['results']['ok_sim']['case_results']), 1)


class Gate6HonestMetricsTest(unittest.TestCase):
    """Fixed action priors are not calibration; small-n proportions carry Wilson intervals."""

    def test_action_prior_outputs_leave_probability_metrics_unmeasured(self):
        res = run_simulator_benchmark(
            ANICCA_FULL_BENCHMARK_CASES[:4],
            {'prior_sim': lambda _c: parse_ampersand_session_items(
                {'data': [{'type': 'message', 'role': 'assistant',
                           'content': [{'type': 'output_text', 'text': '{"action": "pass", "message": ""}'}]}]}
            )},
        )
        m = res['prior_sim']
        self.assertIsNone(m['send_prob_mae'])
        self.assertIsNone(m['prob_dispersion_std'])
        self.assertEqual(m['prob_source'], 'action_prior')
        table = render_markdown_table(res)
        self.assertIn('UNMEASURED (no model confidence)', table)
        self.assertIn('4/4', table)

    def test_wilson_interval_matches_reference_values(self):
        from models.manager.eval.simulator_benchmark import wilson_interval

        lo, hi = wilson_interval(19, 20)
        self.assertAlmostEqual(lo, 0.7639, places=3)
        self.assertAlmostEqual(hi, 0.9911, places=3)
        self.assertEqual(wilson_interval(0, 0), (0.0, 0.0))

    def test_send_over_prompted_180_chars_fails_quality(self):
        case = BenchmarkCase(
            case_id='long', surface='chat', context='ctx',
            expected_action='send', expected_send_prob=0.8,
        )
        long_text = 'あ' * 200
        res = run_simulator_benchmark([case], {'long_sim': lambda _c: {'action': 'send', 'prob_send': 0.8, 'text': long_text}})
        self.assertAlmostEqual(res['long_sim']['promptfoo_pass_rate'], 0.0)
        self.assertIn('exceeds_prompted_char_limit', res['long_sim']['case_results'][0]['promptfoo_reasons'])


class Gate7LocalTransformersAdapterTest(unittest.TestCase):
    """Open-weights simulators run on local hardware through the same prompt and parser."""

    def test_local_adapter_parses_think_wrapped_json_and_caches_the_model(self):
        from models.manager.eval import simulator_benchmark as sb

        loads = {'n': 0}
        seen = {}

        def fake_loader(_mid):
            loads['n'] += 1

            def _gen(messages, max_new_tokens):
                seen['messages'] = messages
                return '<think>tired user</think>{"action": "pass", "message": ""}'

            return _gen

        sb._LOCAL_MODEL_CACHE.clear()
        case = ANICCA_FULL_BENCHMARK_CASES[0]
        out1 = sb.call_local_transformers(case, hf_model_id='x/y', _loader=fake_loader)
        out2 = sb.call_local_transformers(case, hf_model_id='x/y', _loader=fake_loader)
        sb._LOCAL_MODEL_CACHE.clear()
        self.assertEqual(out1['action'], 'pass')
        self.assertEqual(out2['action'], 'pass')
        self.assertEqual(loads['n'], 1)
        self.assertEqual(seen['messages'][0]['role'], 'system')

    def test_halo_needs_its_adapter_so_it_has_no_plain_transformers_id(self):
        from models.manager.eval.simulator_benchmark import local_transformers_id

        self.assertIsNone(local_transformers_id('halo-gemma-2b'))
        self.assertEqual(local_transformers_id('mimesis-4b'), 'phanviethoang1512/MIMESIS-4B')


class Gate8LocalLoadSettingsTest(unittest.TestCase):
    def test_t4_gets_fp16_and_4bit_stays_fp16_compute(self):
        from models.manager.eval.simulator_benchmark import local_load_settings

        self.assertEqual(local_load_settings(has_gpu=True, bf16_ok=False, load_4bit=False)['dtype'], 'float16')
        self.assertEqual(local_load_settings(has_gpu=True, bf16_ok=True, load_4bit=False)['dtype'], 'bfloat16')
        q = local_load_settings(has_gpu=True, bf16_ok=False, load_4bit=True)
        self.assertTrue(q['load_4bit'])
        self.assertFalse(local_load_settings(has_gpu=False, bf16_ok=False, load_4bit=True)['load_4bit'])
        self.assertEqual(
            local_load_settings(has_gpu=True, bf16_ok=False, load_4bit=False, dtype_override='float32')['dtype'],
            'float32',
        )


if __name__ == '__main__':
    unittest.main()
