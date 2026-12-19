"""Test the real /manager/twin handler in isolation without user data or providers."""
import ast
import asyncio
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[4]
API = ROOT / 'models/manager/product/http_api.py'
CLIENT = ROOT / 'apps/mobile/anicca-ios/aniccaios/V13/ChatClient.swift'


class HTTPException(Exception):
    def __init__(self, status_code, detail):
        self.status_code = status_code
        self.detail = detail


class TestRequest:
    def __init__(self, body):
        self.body = body

    async def json(self):
        return self.body


class TwinFixture:
    def __init__(self):
        self.writes = 0

    def create(self, owner, answers):
        self.writes += 1
        return {'created': True}

    def profile(self, owner):
        return None

    def stats(self, owner):
        return {}


class HabitFixture:
    def __init__(self):
        self.inferences = 0

    def infer_and_store(self, *args):
        self.inferences += 1
        return []


def twin_handler(twin, habits):
    # Exercise the real handler body. The inline duplicate framework import
    # is replaced by a synchronous worker stub; all request/data are synthetic.
    handler = next(node for node in ast.walk(ast.parse(API.read_text(encoding='utf-8')))
                   if isinstance(node, ast.AsyncFunctionDef) and node.name == 'twin_create')
    handler.decorator_list = []
    for node in ast.walk(handler):
        for field, value in ast.iter_fields(node):
            if isinstance(value, list):
                value[:] = [child for child in value if not
                            (isinstance(child, ast.ImportFrom) and child.module == 'starlette.concurrency')]

    async def subject(request):
        return 'synthetic-authenticated-owner'

    async def run_in_threadpool(call, *args):
        return call(*args)

    scope = dict(subject=subject, twin=twin, habits=habits, Request=TestRequest,
                 HTTPException=HTTPException, run_in_threadpool=run_in_threadpool,
                 _habits_list=lambda owner: [])
    exec(compile(ast.Module(body=[handler], type_ignores=[]), str(API), 'exec'), scope)
    return scope['twin_create']


class HabitConsentHoldTests(unittest.TestCase):
    def setUp(self):
        self.twin = TwinFixture()
        self.habits = HabitFixture()
        self.run_request = twin_handler(self.twin, self.habits)

    def test_conversation_inference_cannot_start_or_write(self):
        for source in ('chat', 'voice', 'interview'):
            for flags in ({}, {'learning_consent': True}, {'habit_inference_consent': True}):
                with self.subTest(source=source, flags=flags):
                    request = TestRequest({'habit_signals': [{'source': source, 'text': 'synthetic test'}], **flags})
                    with self.assertRaises(HTTPException) as ctx:
                        asyncio.run(self.run_request(request))
                    self.assertEqual(ctx.exception.status_code, 403)
        self.assertEqual(self.habits.inferences, 0)
        self.assertEqual(self.twin.writes, 0)

    def test_mixed_profile_write_cannot_smuggle_a_habit_signal(self):
        with self.assertRaises(HTTPException) as ctx:
            asyncio.run(self.run_request(TestRequest({'answers': {'age': 'test'}, 'habit_signals': None})))
        self.assertEqual(ctx.exception.status_code, 403)
        self.assertEqual(self.twin.writes, 0)
        self.assertEqual(self.habits.inferences, 0)

    def test_existing_answers_only_profile_write_is_unchanged(self):
        reply = asyncio.run(self.run_request(TestRequest({'answers': {'age': 'test'}})))
        self.assertEqual(reply, {'profile': {'created': True}, 'habits': []})
        self.assertEqual(self.twin.writes, 1)
        self.assertEqual(self.habits.inferences, 0)

    def test_shared_client_hook_has_no_data_or_network_path(self):
        source = CLIENT.read_text(encoding='utf-8')
        body = source.split('func inferHabits(', 1)[1].split('\n    }', 1)[0]
        body = body.split('async -> [InferredHabit]? {', 1)[1]
        self.assertEqual(body.strip(), 'return nil')


if __name__ == '__main__':
    unittest.main()
