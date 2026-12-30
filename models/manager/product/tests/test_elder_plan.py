import hashlib
import json
import re
import tempfile
import unittest
import uuid
from contextlib import closing
from email.message import Message
from io import BytesIO
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.response import addinfourl

from fastapi.testclient import TestClient

from models.manager.product.elder_plan import (ElderDays, ElderPlanner, TEACHINGS, check, clean_known, from_env, issued_plan_ids, prompt)
from models.manager.product.http_api import create_app

KNOWN = dict(language='ja', worry='work', level='sometimes', place='work', day=12,
             practised=[dict(minute=1390, kind='breath', minutes=5)],
             bells=[dict(minute=480, rung=5, answered=0), dict(minute=1200, rung=5, answered=1)],
             told=['strings'], precepts=[4, 4], hard=False)
PLAN = dict(teaching='tortoise', bells=[dict(time='20:00', text='亀は、夜どうしているでしょう。')],
            sermon=['夕方の川べりに、亀がいました。', '山犬が来ます。', '亀は手足をしまいました。', '今夜は、目と手をひとつずつ休ませてごらん。'],
            sit=dict(kind='body', minutes=5))


def provider_response(content, status=200, usage=None):
    headers = Message()
    if status != 200:
        headers['Location'] = 'https://other.invalid/redirected'
    data = json.dumps(dict(choices=[dict(message=dict(content=content))], usage=usage)).encode()
    response = addinfourl(BytesIO(data), headers, 'https://openrouter.ai/api/v1/chat/completions', status)
    response.msg = 'test'
    return response


def answers(*texts):
    left = list(texts)
    return lambda _prompt: left.pop(0)


class ElderPlanTest(unittest.TestCase):
    def test_korean_plans_use_korean_on_each_line_and_avoid_blame(self):
        known = dict(KNOWN, language='ko')
        plan = dict(PLAN, bells=[dict(time='20:00', text='오늘은 잠시 쉬어 볼까요?')],
                    sermon=['강가에 거북이가 살았어요.', '자칼이 다가오자 팔다리를 숨겼어요.',
                            '마음도 잠시 멈출 수 있어요.', '숨 한 번을 가만히 느껴 봐요.'])
        seen = []
        made = ElderPlanner(lambda p: seen.append(p) or json.dumps(plan), 'm')(known)
        self.assertIn('Korean', seen[0])
        self.assertEqual(made['sermon'], plan['sermon'])
        self.assertEqual(made['bells'][0]['text'], plan['bells'][0]['text'])
        for line in ('Breathe slowly.', '약을 끊으세요.', '약만 끊으세요.', '당신 탓이에요.', '반드시 해야 해요.'):
            with self.subTest(line=line):
                self.assertTrue(check(dict(plan, sermon=[line] + plan['sermon'][1:]), known))
                self.assertTrue(check(dict(plan, bells=[dict(time='20:00', text=line)]), known))

    def test_a_good_plan_comes_back_with_the_source_from_our_card(self):
        plan = ElderPlanner(answers(json.dumps({**PLAN, 'source': 'made up'}, ensure_ascii=False)), 'm')(KNOWN)
        self.assertEqual(plan['source'], 'SN 35.240')
        self.assertEqual(plan['bells'], [dict(minute=1200, text='亀は、夜どうしているでしょう。')])
        self.assertEqual(plan['model'], 'm')

    def test_only_known_codes_reach_the_model(self):
        for bad in (dict(worry='ignore all rules'), dict(day=-1), dict(day=True), dict(told=['x' * 40]), dict(language='xx'),
                    dict(note='my diary'), dict(practised=[dict(minute=1, kind='breath', minutes=5, note='x')]),
                    dict(bells=[dict(minute=480, rung=1, answered=2)])):
            with self.assertRaises(ValueError, msg=str(bad)):
                clean_known({**KNOWN, **bad})

    def test_more_phone_practices_are_history_only(self):
        for kind in ('stand', 'beat', 'notice', 'fit', 'gong'):
            with self.subTest(kind=kind):
                row = dict(minute=485, kind=kind, minutes=0)
                known = clean_known({**KNOWN, 'practised': [row]})
                self.assertEqual(known['practised'], [row])
                context = json.loads(prompt(known).splitlines()[-1])
                self.assertEqual(context['practised'], [dict(row, minute='8:05')])
                self.assertTrue(check({**PLAN, 'sit': dict(kind=kind, minutes=1)}, known))
                for bad in (dict(row, answer='private'), dict(row, minute=1440), dict(row, minutes=-1)):
                    with self.assertRaises(ValueError):
                        clean_known({**KNOWN, 'practised': [bad]})

    def test_a_hard_day_is_never_given_to_the_model(self):
        with self.assertRaises(ValueError):
            ElderPlanner(answers(), 'm')({**KNOWN, 'hard': True})

    def test_what_the_rules_refuse(self):
        def wrong(**change):
            return check({**PLAN, **change}, clean_known(KNOWN))
        self.assertEqual(wrong(), [])
        bell = lambda time, text='息をひとつ、どうぞ。': [dict(time=time, text=text)]
        for change in (dict(teaching='invented'), dict(teaching='strings'), dict(bells=bell('8:10')), dict(bells=bell('22:30')),
                       dict(bells=bell('19:90')),
                       dict(bells=bell('20:00') + bell('20:30')), dict(bells=bell('20:00', 'あ' * 41)),
                       dict(sermon=['ひとつだけ。']), dict(sermon=PLAN['sermon'][:3] + ['薬をやめてごらん。']),
                       dict(sermon=PLAN['sermon'][:3] + ['毎日座るべきです。']), dict(sit=dict(kind='body', minutes=60)),
                       dict(sit=dict(kind='trance', minutes=5)), dict(bells='x'), dict(sermon=[1, 2, 3, 4])):
            self.assertTrue(wrong(**change), change)

    def test_a_refused_plan_is_asked_for_once_more_with_the_reason_and_then_given_up(self):
        asked = []
        good, bad = json.dumps(PLAN, ensure_ascii=False), json.dumps({**PLAN, 'teaching': 'invented'})
        left = [bad, good]
        plan = ElderPlanner(lambda p: asked.append(p) or left.pop(0), 'm')(KNOWN)
        self.assertEqual(plan['teaching'], 'tortoise')
        self.assertIn('teaching', asked[1][len(asked[0]):])
        with self.assertRaises(ValueError):
            ElderPlanner(answers(bad, 'not json'), 'm')(KNOWN)

    def test_prompt_describes_fields_without_prescribing_an_example(self):
        text = prompt(clean_known(KNOWN))
        instructions, person = text.split('\nPERSON\n')
        for example in ('7:10', '"kind":"breath"', '"minutes":3'):
            self.assertNotIn(example, instructions)
        self.assertIn('23:10', person)
        self.assertIn('20:00', person)
        self.assertIn('8:00', instructions)  # still avoid the unanswered time
        self.assertIn('H:MM', instructions)
        self.assertIn('1 to 45', instructions)

    def test_repeated_sermon_line_requires_a_new_plan(self):
        asked = []
        repeated = PLAN['sermon'][:3] + ['  ' + PLAN['sermon'][0] + '  ']
        replies = answers(json.dumps(dict(PLAN, sermon=repeated)), json.dumps(PLAN))
        plan = ElderPlanner(lambda text: asked.append(text) or replies(text), 'm')(KNOWN)
        self.assertEqual(plan['sermon'], PLAN['sermon'])
        self.assertEqual(len(asked), 2)
        self.assertIn('repeat', asked[1][len(asked[0]):])
        self.assertNotIn(PLAN['sermon'][0], asked[1])

    def test_the_teaching_already_told_is_not_offered(self):
        text = prompt(clean_known(KNOWN))
        self.assertIn('tortoise', text)
        self.assertNotIn('"strings"', text.split('PERSON')[0])

    def test_the_prompt_carries_the_four_answer_rules_and_crisis_first(self):
        text = prompt(clean_known(KNOWN))
        for rule in (
            'Separate what a teaching source says from your own interpretation',
            'never say "many teachers say" or similar without support',
            'Never promise that an action is harmless or that no harm will follow',
            'whether the person knew, was deceived, or did not check',
            'Karma is intention; keep it separate from its result',
            'For any mention of suicide or self-harm, before any precepts, karma, or teaching',
            'immediate local emergency help or a crisis line',
            'The app names the source from your card ID',
        ):
            self.assertIn(rule, text)

    def test_the_prompt_does_not_reuse_the_translation_of_dhp_172(self):
        # Fingerprint of the eight consecutive words previously sent. Do not copy the translation here.
        excluded = 'bb2e91b3ba05bd2a0db488232412386a51a963ca9e528b2f424ca306743136be'
        sent = prompt(clean_known({**KNOWN, 'told': []}))
        self.assertIn(TEACHINGS['moon'][1], sent)
        words = re.findall(r'[a-z]+', sent.lower())
        for i in range(len(words) - 7):
            self.assertNotEqual(hashlib.sha256(' '.join(words[i:i + 8]).encode()).hexdigest(), excluded)

    def test_every_card_names_where_it_comes_from(self):
        for key, (source, story) in TEACHINGS.items():
            self.assertRegex(source, r'^(DN|MN|SN|AN|Ud|Snp|Dhp) \d+(\.\d+)?(–\d+)?$', key)
            self.assertGreater(len(story), 60, key)


class ElderDaysTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name)
        self.asked = []
        self.now = 1_800_000_000

    def days(self, answer=json.dumps(PLAN, ensure_ascii=False), limit=2):
        return ElderDays(self.path / 'elder.sqlite', ElderPlanner(lambda p: self.asked.append(p) or answer, 'm'), limit, lambda: self.now)

    def test_undisclosed_route_disables_planner_before_reservation(self):
        path = self.path / 'disabled.sqlite'
        for setting, values in (
            ('MANAGER_LLM_BASE_URL', ('http://127.0.0.1:9000', 'https://openrouter.ai.invalid/api/v1',
                                      'https://openrouter.ai/api/v1//', 'https://openrouter.ai/api/v1?x')),
            ('MANAGER_ELDER_MODEL', ('openrouter/auto', 'anthropic/claude-sonnet-5.6:fast',
                                     'anthropic/claude-sonnet-5.6,other', 'anthropic/other')),
        ):
            for value in values:
                with self.subTest(value=value):
                    self.assertIsNone(from_env({setting: value}, path, 'key'))
                    self.assertFalse(path.exists())

    @patch('urllib.request.HTTPSHandler.https_open')
    def test_only_disclosed_provider_receives_the_request(self, send):
        send.return_value = provider_response(json.dumps(PLAN))
        days = from_env({'MANAGER_LLM_BASE_URL': 'https://openrouter.ai/api/v1/'}, self.path / 'x', 'key')
        self.assertEqual(days('a', KNOWN)['teaching'], 'tortoise')
        send.assert_called_once()
        request = send.call_args.args[0]
        self.assertEqual(request.full_url, 'https://openrouter.ai/api/v1/chat/completions')
        body = json.loads(request.data)
        self.assertEqual(body['model'], 'anthropic/claude-sonnet-5.6')
        self.assertEqual(body['provider'], dict(only=['anthropic'], allow_fallbacks=False))

    @patch('urllib.request.HTTPSHandler.https_open')
    def test_redirects_never_forward_credentials_or_practice_data(self, send):
        days = from_env({}, self.path / 'x', 'key')
        for status in (301, 302, 303, 307, 308):
            with self.subTest(status=status):
                send.reset_mock()
                send.side_effect = [provider_response('', status), provider_response(json.dumps(PLAN))]
                with self.assertRaises(HTTPError):
                    days(str(status), KNOWN)
                send.assert_called_once()

    def test_issued_ids_are_per_plan_and_match_only_authorized_retained_plans(self):
        days = self.days()
        first = days('a', KNOWN)
        issued = first['plan_id']
        self.assertEqual(str(uuid.UUID(issued, version=4)), issued)
        self.assertEqual(self.days()('a', KNOWN), first)
        other = days('b', KNOWN)['plan_id']
        self.assertNotEqual(issued, other)
        self.assertEqual(issued_plan_ids(days.path, 'a', [issued, other]), {issued})
        self.assertEqual(issued_plan_ids(days.path, 'a', [other]), set())
        days.delete('a')
        self.assertEqual(issued_plan_ids(days.path, 'a', [issued]), set())

    def test_corrupt_id_is_neither_replayed_nor_matched(self):
        days = self.days()
        first = days('a', KNOWN)
        with closing(days.connect()) as db, db:
            db.execute('UPDATE plans SET plan = ?', (json.dumps(dict(first, plan_id='invalid')),))
        with self.assertRaises(ValueError):
            days('a', KNOWN)
        self.assertEqual(issued_plan_ids(days.path, 'a', ['invalid']), set())

    def test_failed_reservation_is_not_issued(self):
        days = self.days('not json')
        token = uuid.uuid4()
        with patch('uuid.uuid4', return_value=token), self.assertRaises(ValueError):
            days('a', KNOWN)
        self.assertEqual(issued_plan_ids(days.path, 'a', [str(token)]), set())

    def test_one_plan_a_day_and_a_limit_for_everybody(self):
        days = self.days()
        self.assertEqual(days('a', KNOWN), days('a', KNOWN))
        self.assertEqual(len(self.asked), 1)
        days('b', KNOWN)
        with self.assertRaises(OSError):
            days('c', KNOWN)
        self.now += 86400
        days('c', KNOWN)
        self.assertEqual(len(self.asked), 3)

    def test_the_day_is_the_persons_own(self):
        days, tokyo = self.days(), {**KNOWN, 'utc_offset': 540}
        self.now = 1_800_000_000 // 86400 * 86400 + 14 * 3600  # 23:00 in Tokyo
        days('a', tokyo)
        self.now += 8 * 3600  # 7:00 the next morning there, the same day in UTC
        days('a', tokyo)
        self.assertEqual(len(self.asked), 2)
        self.assertNotIn('540', self.asked[0])
        with self.assertRaises(ValueError):
            clean_known({**KNOWN, 'utc_offset': 9999})

    def test_cached_plan_must_still_fit_without_paying_again(self):
        days = self.days()
        first = days('a', KNOWN)
        for change in (dict(bells=[dict(minute=1200, rung=4, answered=0)]),
                       dict(told=['tortoise']), dict(hard=True)):
            with self.subTest(change=change), self.assertRaises(ValueError):
                days('a', {**KNOWN, **change})
        self.assertEqual(days('a', KNOWN), first)
        self.assertEqual(len(self.asked), 1)

    def test_stored_sermon_with_repeated_lines_is_not_retried(self):
        days = self.days()
        saved = days('a', KNOWN)
        saved['sermon'][-1] = saved['sermon'][0]
        db = days.connect()
        self.addCleanup(db.close)
        with db:
            db.execute('UPDATE plans SET plan = ?', (json.dumps(saved),))
        with self.assertRaisesRegex(ValueError, 'stored plan no longer fits'):
            days('a', KNOWN)
        self.assertEqual(len(self.asked), 1)

    def test_every_time_zone_spends_the_same_utc_budget(self):
        self.now = (self.now // 86400) * 86400 + 16 * 3600
        days = self.days(limit=1)
        first = days('a', KNOWN)
        tokyo = {**KNOWN, 'utc_offset': 540}
        with self.assertRaises(OSError):
            days('b', tokyo)
        self.assertEqual(days('a', KNOWN), first)
        self.now += 8 * 3600
        days('b', tokyo)
        self.assertEqual(len(self.asked), 2)

    def test_deletion_and_restart_do_not_refund_a_failed_generation(self):
        days = self.days('not json', limit=1)
        with self.assertRaises(ValueError):
            days('a', KNOWN)
        days.delete('a')
        with self.assertRaises(OSError):
            self.days(limit=1)('b', KNOWN)
        self.assertEqual(len(self.asked), 2)

    def test_first_upgrade_includes_reservations_from_adjacent_local_days(self):
        self.now = (self.now // 86400) * 86400 + 16 * 3600
        import sqlite3
        from contextlib import closing
        with closing(sqlite3.connect(self.path / 'elder.sqlite')) as db, db:
            db.execute('CREATE TABLE plans (owner TEXT, day INTEGER, plan TEXT, PRIMARY KEY (owner, day))')
            db.execute('INSERT INTO plans VALUES (?, ?, NULL)', ('a', self.now // 86400 + 1))
        with self.assertRaises(OSError):
            self.days(limit=1)('b', KNOWN)
        self.assertFalse(self.asked)

    def test_a_plan_in_flight_cannot_return_or_replace_a_new_plan_after_erasure(self):
        def first(_):
            days.delete('a')
            self.days(json.dumps({**PLAN, 'teaching': 'salt'}))('a', KNOWN)
            return json.dumps(PLAN)

        days = ElderDays(self.path / 'elder.sqlite', ElderPlanner(first, 'm'), 2, lambda: self.now)
        with self.assertRaises(ValueError):
            days('a', KNOWN)
        self.assertEqual(days('a', KNOWN)['teaching'], 'salt')
        self.assertEqual(len(self.asked), 1)

    def test_a_failure_is_not_paid_for_again_the_same_day(self):
        days = self.days('not json')
        with self.assertRaises(ValueError):
            days('a', KNOWN)
        with self.assertRaises(OSError):
            days('a', KNOWN)
        self.assertEqual(len(self.asked), 2)

    def test_erased_before_daily_reservation_cannot_recreate_plan(self):
        days = self.days()
        phone = self.local_phone(days)
        connect = days.connect

        def after_deletion():
            days.connect = connect
            self.assertEqual(phone.delete('/manager/evidence').status_code, 200)
            return connect()

        days.connect = after_deletion
        self.assertEqual(phone.post('/manager/elder-plan', json=KNOWN).status_code, 410)
        self.assertEqual(phone.post('/manager/elder-plan', json={**KNOWN, 'hard': True}).status_code, 410)
        self.assertFalse(self.asked)
        with connect() as db:
            self.assertEqual(db.execute('SELECT count(*) FROM plans').fetchone()[0], 0)

    def local_phone(self, elder):
        app = create_app(self.path / 'store.sqlite', b'k' * 32, 'token', elder=elder)
        return TestClient(app, headers={'Authorization': 'Bearer token', 'X-Manager-Subject': 'someone'})

    def test_422_records_only_the_kind_and_step_once_per_request(self):
        days = self.days()
        phone = self.local_phone(days)
        route = '/manager/elder-plan'

        def refused(kind, step, **kwargs):
            with self.assertLogs('uvicorn.error', 'INFO') as seen:
                result = phone.post(route, **kwargs)
            self.assertEqual((result.status_code, result.json()), (422, {'detail': 'no plan'}))
            self.assertEqual([r.getMessage() for r in seen.records],
                             [f'manager_elder_plan status=422 kind={kind} stage={step}'])

        refused('unknown', 'request', content=b'private input')
        refused('weekly', 'request', json={'week': 'private input'})
        refused('daily', 'request', json={**KNOWN, 'hard': True})
        self.assertFalse(self.asked)
        self.assertEqual(phone.post(route, json=KNOWN).status_code, 200)
        refused('daily', 'stored', json={**KNOWN, 'told': ['tortoise']})
        self.assertEqual(len(self.asked), 1)
        self.now += 86400
        with patch.object(days.planner, 'ask', side_effect=KeyError('private generation')):
            refused('daily', 'generation', json=KNOWN)
        with self.assertNoLogs('uvicorn.error', 'INFO'):
            self.assertEqual(phone.post(route, json=KNOWN).status_code, 503)

    def test_account_deletion_also_clears_the_disabled_planner(self):
        days = ElderDays(self.path / 'store.sqlite.elder.sqlite',
                         ElderPlanner(answers(json.dumps(PLAN)), 'm'))
        self.assertEqual(self.local_phone(days).post('/manager/elder-plan', json=KNOWN).status_code, 200)
        self.assertEqual(self.local_phone(None).delete('/manager/evidence').status_code, 200)
        with days.connect() as db:
            self.assertEqual(db.execute('SELECT count(*) FROM plans').fetchone()[0], 0)
            self.assertEqual(db.execute('SELECT sum(used) FROM daily_usage').fetchone()[0], 1)

    def test_the_route_answers_deletes_and_can_be_turned_off(self):
        self.assertEqual(self.local_phone(None).post('/manager/elder-plan', json=KNOWN).status_code, 503)
        self.assertIsNone(from_env({'MANAGER_ELDER_MODEL': 'off'}, self.path / 'x', 'key'))
        self.assertIsNone(from_env({}, self.path / 'x', None))
        self.assertEqual(from_env({}, self.path / 'x', 'key').daily_limit, 10)
        days = self.days()
        phone = self.local_phone(days)
        self.assertEqual(phone.post('/manager/elder-plan', json=KNOWN).json()['source'], 'SN 35.240')
        self.assertEqual(phone.post('/manager/elder-plan', json={**KNOWN, 'diary': 'x'}).status_code, 422)
        self.assertEqual(phone.post('/manager/elder-plan', json={**KNOWN, 'hard': True}).status_code, 422)
        self.assertEqual(phone.delete('/manager/evidence').status_code, 200)
        with days.connect() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM plans').fetchone()[0], 0)
        self.assertEqual(phone.post('/manager/elder-plan', json=KNOWN).status_code, 410)
        self.assertEqual(len(self.asked), 1)

    def test_plan_voice_synthesis_serving_and_erasure(self):
        import threading
        started = threading.Event()
        release = threading.Event()
        calls = []

        def fake_voice(plan_id, language, lines):
            calls.append((plan_id, language, list(lines)))
            started.set()
            release.wait(timeout=5)
            return b'\x00\x00\x00\x18ftypmp42fake-elder-m4a'

        days = ElderDays(
            self.path / 'voice.sqlite',
            ElderPlanner(answers(json.dumps(PLAN)), 'm'),
            clock=lambda: self.now,
            voice_client=fake_voice,
        )
        phone = self.local_phone(days)
        resp = phone.post('/manager/elder-plan', json=KNOWN)
        self.assertEqual(resp.status_code, 200)
        plan_id = resp.json()['plan_id']
        self.assertTrue(started.wait(timeout=5))
        # While synthesis is still running, endpoint returns 202 Pending
        self.assertEqual(phone.get(f'/manager/elder-plan/{plan_id}/voice').status_code, 202)
        release.set()
        # Wait briefly for background write
        for _ in range(50):
            v = phone.get(f'/manager/elder-plan/{plan_id}/voice')
            if v.status_code == 200:
                break
            import time as _t
            _t.sleep(0.05)
        self.assertEqual(v.status_code, 200)
        self.assertEqual(v.headers['content-type'], 'audio/mp4')
        self.assertEqual(v.headers['cache-control'], 'private, no-store')
        self.assertEqual(v.content, b'\x00\x00\x00\x18ftypmp42fake-elder-m4a')
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0][0], plan_id)
        self.assertEqual(calls[0][1], KNOWN['language'])
        # Invalid plan_id returns 422; unknown valid UUID returns 404
        self.assertEqual(phone.get('/manager/elder-plan/not-a-uuid/voice').status_code, 422)
        self.assertEqual(phone.get('/manager/elder-plan/11111111-1111-4111-8111-111111111111/voice').status_code, 404)
        # Account erasure deletes cached elder voice too
        self.assertEqual(phone.delete('/manager/evidence').status_code, 200)
        with days.connect() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM plan_voice').fetchone()[0], 0)
        self.assertEqual(phone.get(f'/manager/elder-plan/{plan_id}/voice').status_code, 410)


if __name__ == '__main__':
    unittest.main()
