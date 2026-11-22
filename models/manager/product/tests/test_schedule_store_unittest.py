import json
import tempfile
import unittest
import uuid
from concurrent.futures import ThreadPoolExecutor
from models.manager.product.interventions import InterventionStore, validate_push_text

class ScheduleTests(unittest.TestCase):
    def test_schedule_restart_concurrent_replay(self):
        with tempfile.TemporaryDirectory() as root:
            path = root + '/db'
            times = ['09:17', '12:23', '15:41', '19:09']
            def model(ctx):
                return dict(notification_times=times, candidates=[
                    dict(id='a', kind='action', text='ひと息つこう。', probability=.9),
                    dict(id='b', kind='none', text='', probability=.1)])
            context = dict(time_band='morning', language='ja', desired_state='calm', source='notification')
            def decide(slot, key=None, day='2026-11-22'):
                return InterventionStore(path, model, draw=lambda: 0).decide_push(
                    'person', key or str(uuid.uuid4()), context,
                    dict(profile={}, recent_reactions=[], local_day=day, slot=slot))
            self.assertFalse(decide('09:00')['send'])
            first = decide('09:17')
            self.assertTrue(first['send'])
            self.assertEqual(first['daily_quantity'], 4)
            self.assertFalse(decide('09:17', first['delivery_id'])['send'])
            with ThreadPoolExecutor(4) as pool:
                results = list(pool.map(lambda _: decide('12:23'), range(4)))
            self.assertEqual(sum(r['send'] for r in results), 1)
            self.assertTrue(decide('15:41')['send'])
            self.assertTrue(decide('19:09')['send'])
            self.assertTrue(decide('09:17', day='2026-11-23')['send'])
            with InterventionStore(path, model).connect() as db:
                self.assertEqual(json.loads(db.execute('SELECT times FROM notification_plans LIMIT 1').fetchone()[0]), times)

    def test_banner_validation(self):
        for text in ('あ'*40, 'a'*80):
            validate_push_text(text)
        for text in ('あ'*41, 'a'*81, 'hello\nworld', '   '):
            with self.assertRaises(ValueError):
                validate_push_text(text)

    def test_invalid_plan_rolls_back(self):
        with tempfile.TemporaryDirectory() as root:
            store = InterventionStore(root+'/db', lambda _: dict(notification_times=['25:00'], candidates=[]))
            with self.assertRaises(ValueError):
                store.decide_push('p', str(uuid.uuid4()),
                    dict(time_band='morning', language='en', desired_state='calm', source='notification'),
                    dict(profile={}, recent_reactions=[], local_day='2026-11-22', slot='09:00'))
            with store.connect() as db:
                self.assertEqual(db.execute('SELECT count(*) FROM notification_plans').fetchone()[0], 0)

if __name__ == '__main__':
    unittest.main()
