"""Made-up people with known answers. No real person's data."""
from datetime import date, timedelta
import json

from models.manager.product.growth import (against_apple, first_week, people_by_state, people_needed, read_export, report,
                                           return_rates, state, today_work)

T = date(2026, 12, 25)


def ago(*n):
    return {T - timedelta(days=x) for x in n}


def test_every_edge_of_the_seven_states():
    assert state(ago(0), T) == 'new'
    assert state(ago(0, 6), T) == 'current'
    assert state(ago(0, 7), T) == state(ago(0, 29), T) == 'reactivated'
    assert state(ago(0, 30), T) == 'resurrected'
    assert state(ago(1), T) == state(ago(6), T) == 'at_risk_week'
    assert state(ago(7), T) == state(ago(29), T) == 'at_risk_month'
    assert state(ago(30), T) == 'dormant'
    assert state(set(), T) is None and state({T + timedelta(days=1)}, T) is None


def test_day_week_and_month_add_up_to_a_plain_count():
    people = [ago(*{(i * k) % 47 for k in range(1, 1 + i % 5)}) for i in range(1, 200)]
    c = people_by_state(people, T)
    for name, width in (('day', 1), ('week', 7), ('month', 30)):
        assert c[name] == sum(any(0 <= (T - d).days < width for d in p) for p in people)


def test_return_rate_follows_people_from_one_day_to_the_next():
    r = return_rates([ago(3, 2), ago(3)], T)
    assert r['new'] == {'came_back': 1, 'of': 2, 'rate': .5}
    assert r['current'] == {'came_back': 0, 'of': 1, 'rate': 0}


def test_export_keeps_only_the_live_app_and_uses_local_days():
    def line(**p):
        base = {'app_id': 'ai.anicca.app.ios', 'app_environment': 'production', 'distinct_id': 'a', 'time': 1798128000,
                'ran_test_build': False, 'first_download_day': '2026-12-24'}
        return json.dumps({'event': 'app_opened', 'properties': {**base, **p}})
    people = read_export([line(), line(distinct_id='b', app_environment='sandbox'), line(distinct_id='c', app_id='x'), ''])
    assert people == {'a': {'app_opened': {date(2026, 12, 25)}}}   # 16:00 UTC is already the 25th in Tokyo


def person(start, allowed=True, practised=()):
    return {'onboarding_started': ago(start), **({'notification_allowed': ago(start)} if allowed else {}),
            'practice_done': {T - timedelta(days=start - d) for d in practised}}


def test_first_week_waits_until_the_week_is_over_and_stops_at_a_gap():
    people = {'full': person(20, practised=(0, 1, 7)), 'gap': person(20, practised=(1, 7)),
              'refused': person(20, allowed=False, practised=(0, 1, 7)), 'too_new': person(3, practised=(0,))}
    assert [s['people'] for s in first_week(people, T)] == [3, 2, 1, 1, 1]


def test_only_a_yes_counts_as_allowing_notifications():
    def answer(result):
        return json.dumps({'event': 'notification_permission_result', 'properties': {
            'app_id': 'ai.anicca.app.ios', 'app_environment': 'production', 'distinct_id': result,
            'time': 1798128000, 'result': result,
            'ran_test_build': False, 'first_download_day': '2026-12-24'}})
    assert set(read_export([answer('allowed'), answer('denied'), answer('skipped')])) == {'allowed'}


def test_todays_work_matches_what_the_numbers_can_carry():
    def steps(*n):
        return [{'step': str(i), 'people': x} for i, x in enumerate(n)]
    assert today_work(steps(100, 50), 10, ['practice_done'])['do'] == 'measure'
    assert today_work(steps(12, 3), 12)['do'] == 'watch_people'
    small = today_work(steps(100, 90, 30), 12)
    assert (small['do'], small['leak'], small['lost']) == ('change_and_compare', '1 -> 2', 60)
    assert today_work(steps(5000, 4500, 1500), 5000)['do'] == 'split_test'


def test_people_needed_matches_the_textbook():
    assert people_needed(.2, .3) == 291


def test_report_never_holds_a_person_and_says_what_is_not_sent():
    text = json.dumps(report({'secret-id': {'app_opened': ago(0), 'onboarding_started': ago(0)}}, T))
    assert 'secret-id' not in text
    assert json.loads(text)['today']['steps'] == ['practice_done']


def test_testers_unknowns_and_reinstalls_are_never_new_people():
    def line(who, day='2026-12-24', tester=False, event='onboarding_started'):
        p = {'app_id': 'ai.anicca.app.ios', 'app_environment': 'production', 'distinct_id': who, 'time': 1798128000}
        if tester is not None:
            p['ran_test_build'] = tester
        return json.dumps({'event': event, 'properties': {**p, **({'first_download_day': day} if day else {})}})
    out = {}
    people = read_export([line('new'), line('back', '2026-03-01'), line('back', '2026-03-01', event='app_opened'),
                          line('us', tester=True), line('was_us'), line('was_us', tester=True),
                          line('old_app', None, None)], left_out=out)
    assert set(people) == {'new', 'back'}
    assert 'onboarding_started' in people['new'] and 'onboarding_started' not in people['back']
    assert {k: len(v) for k, v in out.items()} == {'tester': 2, 'unknown': 1}
    assert report(people, T)['new_this_week'] == 1


def test_our_count_is_checked_against_apple():
    assert against_apple(12, 3)['state'] == 'broken'
    assert against_apple(4, 3)['state'] == against_apple(110, 100)['state'] == 'agrees'
    assert against_apple(12, None) == {'state': 'unknown'}


def test_key_numbers_count_three_days_of_practice_not_opens():
    k = report({'sits': {'practice_done': ago(0, 2, 5)}, 'opens': {'app_opened': ago(0, 1, 2, 3)},
                'left': {'app_opened': ago(20)}}, T)['key']
    assert (k['practised_3_days_this_week'], k['day'], k['week'], k['month']) == (1, 2, 2, 3)
