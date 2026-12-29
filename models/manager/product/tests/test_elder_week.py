import json
import tempfile
import unittest
import uuid
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import Mock

from models.manager.product.elder_plan import ElderDays, ElderPlanner, issued_plan_ids
from models.manager.product.elder_week import week_prompt, week_reply


WEEK = [None, dict(minutes=3, deed=None, kept=None), None, None, None, None,
        dict(minutes=None, deed=1, kept=4)]
BODY = dict(language='ja', worry='work', hard=False, utc_offset=540, week=WEEK)
FIRST = ['glass', 'arrows', 'kurabe', 'lute', 'kotoba', 'guest', 'kuyami']
LAST = ['rock', 'isogi', 'raft', 'chou', 'leaves', 'yoru', 'mother']
REPLY = json.dumps(dict(sermons=FIRST))
DAILY_REPLY = json.dumps(dict(teaching='salt', bells=[], sermon=[
    'ひとつまみの塩を思い浮かべよう。', '小さな杯に入れると、しょっぱいね。',
    '大きな川に入れると、どうだろう。', 'いま、ひと息だけ体の広がりを感じてごらん。',
], sit=dict(kind='body', minutes=5)))
START = '2026-12-29'


class ElderWeekTest(unittest.TestCase):
    def test_prompt_keeps_gaps_and_partial_days_but_omits_offset(self):
        prompt = week_prompt(BODY)
        self.assertEqual(prompt, week_prompt(dict(BODY, utc_offset=-840)))
        self.assertNotIn('utc_offset', prompt)
        self.assertNotIn('540', prompt)
        self.assertIn(json.dumps(WEEK), prompt)
        for name in FIRST + LAST:
            self.assertIn(name, prompt)
        for n in (0, 1440):
            week = [dict(minutes=n, deed=0, kept=5)] + [None] * 6
            changed = week_prompt(dict(BODY, week=week, utc_offset=840))
            self.assertNotEqual(changed, prompt)
            self.assertIn(json.dumps(week), changed)

    def test_languages_worries_and_ordered_reply(self):
        for language in ('ja', 'en', 'es', 'fr', 'de', 'pt-BR'):
            for worry in ('work', 'words', 'future', 'blame', 'sleep', 'none'):
                prompt = week_prompt(dict(BODY, language=language, worry=worry))
                self.assertIn(json.dumps(worry), prompt)
            for ids in (FIRST, LAST):
                result = week_reply(json.dumps(dict(sermons=ids)), start=START, language=language)
                self.assertEqual(result, dict(start=START, language=language, sermons=ids))

    def test_invalid_requests(self):
        for body in (None, [], dict(BODY, diary='text'),
                     *({k: v for k, v in BODY.items() if k != key} for key in BODY)):
            with self.subTest(body=body), self.assertRaises(ValueError):
                week_prompt(body)
        for key, invalid in (
            ('language', ['pt', 'xx', [], None]), ('worry', [None, 'other', {}]),
            ('hard', [0, True, None]), ('utc_offset', [841, -841, False, 1.0, '0', None]),
            ('week', [None, '1234567', WEEK[:-1], WEEK + [None], [None] * 7]),
        ):
            for value in invalid:
                with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                    week_prompt(dict(BODY, **{key: value}))

    def test_invalid_days(self):
        day = dict(minutes=0, deed=0, kept=0)
        invalid = [False, [], dict(minutes=0), dict(day, diary='text'), dict.fromkeys(day)]
        for key, high in [('minutes', 1440), ('deed', 1), ('kept', 5)]:
            invalid.extend(dict(day, **{key: v}) for v in (-1, high + 1, True, 0.0, '1', []))
        for value in invalid:
            with self.subTest(day=value), self.assertRaises(ValueError):
                week_prompt(dict(BODY, week=WEEK[:-1] + [value]))

    def test_only_one_object_with_seven_distinct_recorded_ids(self):
        for text in (None, REPLY.encode(), '[]', '{}', REPLY + ' extra', 'prefix ' + REPLY,
                     '{"sermons":[],' + REPLY[1:], json.dumps(dict(sermons=FIRST, text='extra'))):
            with self.subTest(text=text), self.assertRaises(ValueError):
                week_reply(text, start=START, language='ja')
        for ids in ('1234567', None, FIRST[:-1], FIRST + ['rock'], FIRST[:-1] + ['glass'],
                    FIRST[:-1] + ['unknown'], FIRST[:-1] + [[]], FIRST[:-1] + [1]):
            with self.subTest(ids=ids), self.assertRaises(ValueError):
                week_reply(json.dumps(dict(sermons=ids)), start=START, language='ja')

    def test_reply_metadata(self):
        for start in (None, '2026-02-29', '0000-01-01', '2026-1-01', '20261229', '2026-W01-1'):
            with self.subTest(start=start), self.assertRaises(ValueError):
                week_reply(REPLY, start=start, language='ja')
        for language in ('pt', 'zh', None, []):
            with self.subTest(language=language), self.assertRaises(ValueError):
                week_reply(REPLY, start=START, language=language)


class WeekReservationTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / 'elder.sqlite'
        self.now = datetime(2026, 12, 28, 15, tzinfo=timezone.utc).timestamp()  # midnight in Tokyo
        self.ask = Mock(return_value=REPLY)
        self.days = self.restart()

    def restart(self):
        return ElderDays(self.path, ElderPlanner(self.ask, 'm'), daily_limit=2, clock=lambda: self.now)

    def test_first_day_replay_revalidates_request_and_stores_no_history(self):
        first = self.days('a', BODY)
        issued = first['plan_id']
        self.assertEqual(str(uuid.UUID(issued, version=4)), issued)
        self.assertEqual(first, dict(language='ja', start=START, sermons=FIRST, plan_id=issued))
        self.assertEqual(issued_plan_ids(self.path, 'a', [issued]), {issued})
        self.now += 86399
        self.assertEqual(self.restart()('a', BODY), first)
        for invalid in (dict(hard=True), dict(diary='text'), dict(week=[None] * 7)):
            with self.assertRaises(ValueError):
                self.days('a', dict(BODY, **invalid))
        with self.assertRaises(OSError):
            self.days('a', dict(BODY, language='en'))
        self.ask.assert_called_once_with(week_prompt(BODY))
        with closing(self.days.connect()) as db:
            stored = db.execute('SELECT plan FROM plans').fetchone()[0]
            for field in ('minutes', 'kept', 'deed', 'work'):
                self.assertNotIn(field, stored)

    def test_legacy_week_stays_unlinked(self):
        self.days('a', BODY)
        with closing(self.days.connect()) as db, db:
            db.execute('UPDATE plans SET plan = ?', ('week:540:ja:' + REPLY,))
        self.assertEqual(self.restart()('a', BODY), dict(language='ja', start=START, sermons=FIRST))
        self.ask.assert_called_once()

    def test_damaged_cached_answer_is_not_replayed_or_replaced(self):
        self.days('a', BODY)
        with closing(self.days.connect()) as db, db:
            db.execute("UPDATE plans SET plan = replace(plan, 'glass', 'unknown')")
        with self.assertRaises(ValueError):
            self.days('a', BODY)
        self.ask.assert_called_once()

    def test_neither_clock_nor_offset_can_skip_a_week(self):
        self.days('a', BODY)
        midnight = self.now
        for elapsed, offset in [(-86400, 540), (0, -840), (86400, 540), (86400, 0),
                                (7 * 86400 - 1, 840), (7 * 86400, -840)]:
            self.now = midnight + elapsed
            for body in (BODY, dict(language='ja', day=2, hard=False)):
                with self.subTest(elapsed=elapsed, offset=offset), self.assertRaises(OSError):
                    self.days('a', dict(body, utc_offset=offset))
        self.ask.assert_called_once()
        self.assertEqual(self.days('a', BODY)['start'], '2027-01-05')
        self.assertEqual(self.ask.call_count, 2)

    def test_daily_first_keeps_its_cache_and_blocks_a_week_starting_today_or_earlier(self):
        self.ask.return_value = DAILY_REPLY
        daily = dict(language='ja', day=1, hard=False, utc_offset=540)
        first = self.days('a', daily)
        for offset in (540, 0):
            with self.assertRaises(OSError):
                self.days('a', dict(BODY, utc_offset=offset))
        self.assertEqual(self.days('a', daily), first)
        self.ask.assert_called_once()

    def test_daily_reservation_expires_at_midnight_in_the_last_supported_offset(self):
        self.ask.return_value = DAILY_REPLY
        self.days('a', dict(language='ja', day=1, hard=False, utc_offset=0))
        self.ask.return_value = REPLY
        with self.assertRaises(OSError):
            self.days('a', BODY)  # Tokyo has already crossed midnight.
        self.now += 23 * 3600 - 1  # 13:59:59 UTC the following day
        with self.assertRaises(OSError):
            self.days('a', BODY)
        self.ask.assert_called_once()
        self.now += 1
        self.assertEqual(self.days('a', BODY)['start'], START)
        self.assertEqual(self.ask.call_count, 2)

    def test_unfinished_daily_rows_also_block_offset_changes(self):
        with closing(self.days.connect()) as db, db:
            for owner, value in [('old', None), ('failed', 'pending:123')]:
                db.execute('INSERT INTO plans VALUES (?, ?, ?)', (owner, int(self.now // 86400), value))
        for owner in ('old', 'failed'):
            with self.subTest(owner=owner), self.assertRaises(OSError):
                self.days(owner, BODY)
        self.ask.assert_not_called()

    def test_failed_reply_is_not_retried_and_pending_reservation_blocks_both_kinds(self):
        def bad_reply(_):
            with self.assertRaises(OSError):
                self.days('a', BODY)
            return '{}'

        self.ask.side_effect = bad_reply
        with self.assertRaises(ValueError):
            self.days('a', BODY)
        for elapsed in (0, 6 * 86400):
            self.now += elapsed
            for body in (BODY, dict(language='ja', day=2, hard=False, utc_offset=540)):
                with self.assertRaises(OSError):
                    self.restart()('a', body)
        self.ask.assert_called_once()

    def test_invalid_or_erased_request_does_not_consume_shared_utc_budget(self):
        for invalid in (dict(hard=True), dict(week=None), dict(extra=1)):
            with self.assertRaises(ValueError):
                self.days('a', dict(BODY, **invalid))
        with self.assertRaises(PermissionError):
            self.days('a', BODY, require_active=Mock(side_effect=PermissionError))
        self.ask.assert_not_called()
        self.days('a', BODY)
        self.ask.return_value = json.dumps(dict(sermons=LAST))
        self.assertEqual(self.days('b', BODY)['sermons'], LAST)
        self.days.delete('a')
        with self.assertRaises(OSError):
            self.restart()('c', dict(language='ja', hard=False, day=1))
        self.now += 9 * 3600
        self.days('c', BODY)
        self.assertEqual(self.ask.call_count, 3)

    def test_midnight_or_revocation_during_generation_discards_reply(self):
        def midnight(_):
            self.now += 86400
            return REPLY

        self.ask.side_effect = midnight
        with self.assertRaises(ValueError):
            self.days('a', BODY)
        with self.assertRaises(OSError):
            self.days('a', BODY)
        self.ask.side_effect = None
        with self.assertRaises(PermissionError):
            self.days('b', BODY, require_active=Mock(side_effect=[None, PermissionError]))
        with self.assertRaises(OSError):
            self.days('b', BODY)

    def test_erased_reservation_cannot_overwrite_a_replacement(self):
        def replace(_):
            self.days.delete('a')
            self.ask.side_effect = None
            self.ask.return_value = json.dumps(dict(sermons=LAST))
            self.days('a', BODY)
            return REPLY

        self.ask.side_effect = replace
        with self.assertRaises(ValueError):
            self.days('a', BODY)
        self.assertEqual(self.days('a', BODY)['sermons'], LAST)
        self.assertEqual(self.ask.call_count, 2)
