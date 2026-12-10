"""Superpowers TDD suite for Spec 5 Step 1: OSS & Ampersand Simulator Benchmark Harness."""
import unittest

from models.manager.eval.simulator_benchmark import (
    OSS_SIMULATOR_REGISTRY,
    BenchmarkCase,
    build_ampersand_session_request,
    parse_ampersand_response,
    parse_ampersand_session_items,
    render_markdown_table,
    run_simulator_benchmark,
    strip_think_block,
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

        # Preachy adapter fails both pass accuracy and Promptfoo product quality gate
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


if __name__ == '__main__':
    unittest.main()
