import json
import unittest

from models.manager.product.elder_week import week_prompt, week_reply


WEEK = [None, dict(minutes=3, deed=None, kept=None), None, None, None, None,
        dict(minutes=None, deed=1, kept=4)]
BODY = dict(language='ja', worry='work', hard=False, utc_offset=540, week=WEEK)
FIRST = ['glass', 'arrows', 'kurabe', 'lute', 'kotoba', 'guest', 'kuyami']
LAST = ['rock', 'isogi', 'raft', 'chou', 'leaves', 'yoru', 'mother']
REPLY = json.dumps(dict(sermons=FIRST))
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
