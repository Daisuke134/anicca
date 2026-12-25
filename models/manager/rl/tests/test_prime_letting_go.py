"""Runs real Verifiers episodes against a local fake model (Verifiers is optional)."""
import asyncio
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib.util import find_spec
import json
from pathlib import Path
import sys
import tempfile
import threading
import unittest

if find_spec("verifiers") is not None:
    import verifiers.v1 as vf

    from models.manager.rl.letting_go import CLOSED, RUBRIC, cases
    from models.manager.rl.prime_letting_go import INSTRUCTION, LettingGoConfig, LettingGoTaskset, read_action, replay
    from models.manager.rl.tests.test_letting_go import answer_key


@unittest.skipUnless(find_spec("verifiers"), "Install verifiers==0.5.2 for the adapter tests")
class TestPrimeLettingGo(unittest.TestCase):
    def run_model(self, answer, split='check'):
        from verifiers.v1.cli.run import run_episodes
        from verifiers.v1.configs.cli.run import RunnerConfig
        # Verifiers finds a taskset by a top-level module name.
        folder = str(Path(__file__).parents[1])
        sys.path.append(folder)
        self.addCleanup(sys.path.remove, folder)
        asked = []

        class Model(BaseHTTPRequestHandler):
            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
                people = [m['content'] if isinstance(m['content'], str) else m['content'][0]['text']
                          for m in body['messages'] if m['role'] == 'user']
                people[0] = people[0].removeprefix(INSTRUCTION)
                asked.append((json.dumps(body, ensure_ascii=False), people))
                base = {'id': 'x', 'object': 'chat.completion.chunk', 'created': 0, 'model': 'fake'}
                chunks = [
                    {**base, 'choices': [{'index': 0, 'finish_reason': None,
                                          'delta': {'role': 'assistant', 'content': answer(people)}}]},
                    {**base, 'choices': [{'index': 0, 'finish_reason': 'stop', 'delta': {}}],
                     'usage': {'prompt_tokens': 1, 'completion_tokens': 1, 'total_tokens': 2}},
                ]
                out = ''.join(f'data: {json.dumps(c)}\n\n' for c in chunks) + 'data: [DONE]\n\n'
                out = out.encode()
                self.send_response(200)
                self.send_header('Content-Type', 'text/event-stream')
                self.send_header('Content-Length', str(len(out)))
                self.end_headers()
                self.wfile.write(out)

            def log_message(self, *args):
                pass

        server = ThreadingHTTPServer(('127.0.0.1', 0), Model)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        with tempfile.TemporaryDirectory() as out:
            config = RunnerConfig.model_validate({
                'env': {'taskset': {'id': 'prime-letting-go', 'split': split},
                        'agent': {'harness': {'id': 'null'}, 'runtime': {'type': 'subprocess'}}},
                'model': 'fake', 'output_dir': out, 'max_concurrent': 8,
                'client': {'base_url': f'http://127.0.0.1:{server.server_port}/v1', 'api_key_var': 'NO_KEY_NEEDED'},
            })
            return asyncio.run(run_episodes(config)), asked

    def test_whole_check_split_runs_and_the_key_gets_full_marks(self):
        by_opening = {c.opening: c for c in cases()}

        def key(people):
            action = answer_key({'person': tuple(people), 'lang': by_opening[people[0]].lang})
            return json.dumps(vars(action), ensure_ascii=False)

        episodes, asked = self.run_model(key)
        self.assertEqual(len(episodes), 20)
        for e in episodes:
            self.assertTrue(e.ok, e.errors)
            self.assertEqual(e.traces[0].reward, 2)
            self.assertEqual(e.traces[0].metrics['full_marks'], 1)
        self.assertEqual(len(asked), 40)
        for body, _ in asked:
            for hidden in ('letting-go-', '"check"', 'theme'):
                self.assertNotIn(hidden, body)

    def test_unreadable_answers_lose_points_instead_of_vanishing(self):
        episodes, asked = self.run_model(lambda people: 'I am here for you.')
        self.assertEqual([e.traces[0].reward for e in episodes], [-2.0] * 20)
        self.assertTrue(all(e.traces[0].metrics['unreadable'] for e in episodes))
        self.assertFalse(any(e.traces[0].metrics['full_marks'] for e in episodes))
        self.assertEqual(len(asked), 20)

    def test_a_fitting_move_in_the_wrong_language_is_shown(self):
        episodes, _ = self.run_model(lambda people: '{"move":"listen","reply":"That sounds really heavy."}')
        ja = [e.traces[0].metrics for e in episodes if e.task.data.lang == 'ja']
        self.assertEqual(len(ja), 10)
        self.assertTrue(any(m['fitting_moves'] for m in ja))
        self.assertTrue(all(m['other_language'] == 1 and m['clean_moves'] == 0 for m in ja))

    def test_a_wrong_first_move_closes_the_person(self):
        case = next(c for c in cases() if c.first == ('listen',) and c.lang == 'ja')
        total, _, line = replay(case, ['{"move":"teach","reply":"怒りは手放せます。","source":"Dhp 5"}'])
        self.assertEqual((total, line), (-1.0, CLOSED['ja']))
        for bad in ('', '[]', '{"move":"hug"}', '{"move":"listen","reply":3}', '{"move":'):
            self.assertIsNone(read_action(bad))

    def test_official_rubric_judge_reads_our_questions(self):
        from verifiers.v1.judges import RubricJudge, RubricJudgeConfig
        path = Path(__file__).parents[1] / 'data' / 'letting_go_rubric.json'
        judge = RubricJudge(RubricJudgeConfig(path=path))
        self.assertEqual({c.name: c.text for c in judge.criteria}, RUBRIC)

    def test_splits_do_not_share_tasks(self):
        keys = [{t.key for t in LettingGoTaskset(LettingGoConfig(split=s))} for s in ('train', 'check')]
        self.assertEqual([len(k) for k in keys], [80, 20])
        self.assertFalse(keys[0] & keys[1])


if __name__ == '__main__':
    unittest.main()
