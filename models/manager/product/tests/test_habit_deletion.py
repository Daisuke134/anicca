"""Check deletion scope using only an in-memory habit store and fixture subjects."""
import ast
import asyncio
from pathlib import Path
import sqlite3
import unittest

from models.manager.product.habits import HabitInference, HabitStore


API = Path(__file__).resolve().parents[4] / 'models/manager/product/http_api.py'


def delete_handler(*, habits, learning=None, twin=None):
    source = ast.parse(API.read_text(encoding='utf-8'))
    handler = next(node for node in ast.walk(source)
                   if isinstance(node, ast.AsyncFunctionDef) and node.name == 'learning_delete')
    handler.decorator_list = []
    for node in ast.walk(handler):
        for _, value in ast.iter_fields(node):
            if isinstance(value, list):
                value[:] = [element for element in value if not
                            (isinstance(element, ast.ImportFrom) and element.module == 'starlette.concurrency')]

    async def run_in_threadpool(call, *args):
        return call(*args)

    async def subject(request):
        return 'fixture-owner'

    scope = dict(habits=habits, learning=learning, twin=twin, Request=object,
                 subject=subject, run_in_threadpool=run_in_threadpool, _rt2=run_in_threadpool)
    exec(compile(ast.Module(body=[handler], type_ignores=[]), str(API), 'exec'), scope)
    return scope['learning_delete']


class HabitDeletionTests(unittest.TestCase):
    def setUp(self):
        self.store = HabitStore(':memory:')
        self.addCleanup(self.store._conn.close)
        self.store.save('fixture-owner', [{'id': 'owner-row'}])
        self.store.save('fixture-other', [{'id': 'other-row'}])
        self.service = HabitInference('http://fixture.invalid', 'fake-model', store=self.store)

    def test_authenticated_existing_delete_removes_only_that_account(self):
        handler = delete_handler(habits=self.service)
        for _ in range(2):
            self.assertEqual(asyncio.run(handler(object())), {'deleted': True})
        self.assertEqual(self.store.get('fixture-owner'), [])
        self.assertEqual(self.store.get('fixture-other'), [{'id': 'other-row'}])
        self.assertEqual(self.store._conn.execute("SELECT COUNT(*) FROM habits").fetchone(), (1,))

    def test_existing_backends_are_still_deleted(self):
        records = []
        learning = type('Learning', (), {'delete': lambda _, owner: records.append(('learning', owner))})()
        twin = type('Twin', (), {'delete': lambda _, owner: records.append(('twin', owner))})()
        handler = delete_handler(habits=self.service, learning=learning, twin=twin)
        self.assertEqual(asyncio.run(handler(object())), {'deleted': True})
        self.assertEqual(records, [('learning', 'fixture-owner'), ('twin', 'fixture-owner')])
        self.assertEqual(self.store.get('fixture-owner'), [])

    def test_database_failure_is_not_reported_as_successful_deletion(self):
        self.store._conn.execute('DROP TABLE habits')
        handler = delete_handler(habits=self.service)
        with self.assertRaises(sqlite3.OperationalError):
            asyncio.run(handler(object()))

    def test_configurations_without_a_standalone_habit_store_are_unchanged(self):
        self.assertEqual(asyncio.run(delete_handler(habits=None)(object())), {'deleted': True})
        without_store = HabitInference('http://fixture.invalid', 'fake-model')
        self.assertEqual(asyncio.run(delete_handler(habits=without_store)(object())), {'deleted': True})


if __name__ == '__main__':
    unittest.main()
