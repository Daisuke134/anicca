"""Who comes back, who practises, where people leave, and what to do about it today.

People are sorted into Duolingo's seven states (https://blog.duolingo.com/growth-model-duolingo).
The same count is made twice: once for opening the app, once for practising. Practising is the goal;
opening is only the way there. Input is a Mixpanel raw export, one JSON event per line. Output is
counts only, never a person. ``practice_done`` is the one event the app does not send yet.
"""
import argparse
from collections import Counter
from datetime import date, datetime, timedelta, timezone
import json
import math
import sys

APP = 'ai.anicca.app.ios'
OPENED = {'app_opened'}
PRACTISED = {'practice_done'}
ACTIVE = ('new', 'current', 'reactivated', 'resurrected')
AWAY = ('at_risk_week', 'at_risk_month', 'dormant')
STEPS = ('started', 'first_practice', 'notification_allowed', 'returned_next_day', 'practised_day_7')
MIN_TO_NAME_A_LEAK = 30


def read_export(lines, tz_hours=9, left_out=None):
    """{person: {event: {day}}} for people outside the company on the live iPhone app.

    A person counts only when the app says the phone never ran a test build. Older versions do not
    say, so they are left out and counted in ``left_out`` instead of being guessed. ``started`` is
    kept only when Apple's first download date is within a day of the first opening screen, so an
    update or a reinstall is never read as a new person.
    """
    zone, people, first = timezone(timedelta(hours=tz_hours)), {}, {}
    out = {'tester': set(), 'unknown': set()} if left_out is None else left_out
    for line in lines:
        if not line.strip():
            continue
        row = json.loads(line)
        p = row['properties']
        if p.get('app_id') != APP or p.get('app_environment') != 'production' or not p.get('distinct_id'):
            continue
        who = p['distinct_id']
        if p.get('ran_test_build') is not False or not p.get('first_download_day'):
            out.setdefault('tester' if p.get('ran_test_build') else 'unknown', set()).add(who)
            continue
        first[who] = date.fromisoformat(p['first_download_day'])
        day = datetime.fromtimestamp(p['time'], zone).date()
        name = row['event']
        if name == 'notification_permission_result':
            if p.get('result') != 'allowed':
                continue
            name = 'notification_allowed'
        people.setdefault(who, {}).setdefault(name, set()).add(day)
    for who in out.get('tester', ()):  # one test run marks everything the person ever did
        people.pop(who, None)
    for who, events in people.items():
        days = events.get('onboarding_started')
        if days and abs((min(days) - first[who]).days) > 1:
            del events['onboarding_started']
    return people


def state(days, today):
    """One state per person per day. ``days`` are the days the person was active."""
    past = [d for d in days if d <= today]
    if not past:
        return None
    before = [d for d in past if d < today]
    if today in past:
        if not before:
            return 'new'
        gap = (today - max(before)).days
        return 'current' if gap <= 6 else 'reactivated' if gap <= 29 else 'resurrected'
    gap = (today - max(past)).days
    return 'at_risk_week' if gap <= 6 else 'at_risk_month' if gap <= 29 else 'dormant'


def people_by_state(active_days, today):
    c = Counter(filter(None, (state(days, today) for days in active_days)))
    day = sum(c[s] for s in ACTIVE)
    week = day + c['at_risk_week']
    return {**{s: c[s] for s in ACTIVE + AWAY}, 'day': day, 'week': week, 'month': week + c['at_risk_month']}


def return_rates(active_days, today, window=7):
    """Of the people in each active state on one day, how many were active the next day."""
    came, seen = Counter(), Counter()
    for back in range(1, window + 1):
        then = today - timedelta(days=back)
        for days in active_days:
            s = state(days, then)
            if s in ACTIVE:
                seen[s] += 1
                came[s] += then + timedelta(days=1) in days
    return {s: {'came_back': came[s], 'of': seen[s], 'rate': round(came[s] / seen[s], 3) if seen[s] else None}
            for s in ACTIVE}


def reached(events):
    """The first steps this person got through, in order. A step after a gap does not count."""
    start = min(events.get('onboarding_started', ()), default=None)
    if start is None:
        return 0
    opened = set().union(*(events.get(e, set()) for e in OPENED | PRACTISED))
    practised = set().union(*(events.get(e, set()) for e in PRACTISED))
    done = (True, start in practised, bool(events.get('notification_allowed')), start + timedelta(days=1) in opened,
            any(6 <= (d - start).days <= 8 for d in practised))
    return next((n for n, ok in enumerate(done) if not ok), len(done))


def key_numbers(opened, practised, today):
    """The numbers the winners watch. ``None`` means too few people to say, never zero."""
    o, p = people_by_state(opened, today), people_by_state(practised, today)
    three = sum(sum(0 <= (today - d).days < 7 for d in days) >= 3 for days in practised)
    return {'practised_3_days_this_week': three, 'day': o['day'], 'week': o['week'], 'month': o['month'],
            'day_of_month': round(o['day'] / o['month'], 3) if o['month'] else None,
            'current_came_back': return_rates(opened, today)['current']['rate'], 'practised_today': p['day']}


def against_apple(new_people, first_downloads, within=.2):
    """Apple's first downloads are the truth. A large gap means our own count is broken."""
    if first_downloads is None:
        return {'state': 'unknown'}
    gap = abs(new_people - first_downloads)
    return {'state': 'agrees' if gap <= max(1, first_downloads * within) else 'broken',
            'ours': new_people, 'apple': first_downloads}


def first_week(people, today):
    """Only people whose first nine days are complete, so a late arrival is not read as a loss."""
    ripe = [e for e in people.values()
            if e.get('onboarding_started') and (today - min(e['onboarding_started'])).days >= 9]
    got = [reached(e) for e in ripe]
    return [{'step': s, 'people': sum(g > n for g in got)} for n, s in enumerate(STEPS)]


def people_needed(rate, better, power_z=.8416, sure_z=1.96):
    """People in each half of a test to see ``rate`` become ``better`` (80% power, 95% sure)."""
    spread = rate * (1 - rate) + better * (1 - better)
    return math.ceil((sure_z + power_z) ** 2 * spread / (better - rate) ** 2)


def today_work(steps, new_per_week, unmeasured=()):
    """The one thing to do today. Never names a winner from a handful of people."""
    if unmeasured:
        return {'do': 'measure', 'why': 'the app sends no such event yet', 'steps': list(unmeasured)}
    pairs = [(a['people'] - b['people'], a, b) for a, b in zip(steps, steps[1:]) if a['people']]
    if not pairs or steps[0]['people'] < MIN_TO_NAME_A_LEAK:
        return {'do': 'watch_people', 'why': f'{steps[0]["people"] if steps else 0} people is too few to rank steps',
                'how': 'sit with 5 people using the app and fix what stops them'}
    lost, a, b = max(pairs, key=lambda x: x[0])
    rate = b['people'] / a['people']
    need = people_needed(rate, min(.99, rate + .1)) * 2
    weeks = math.ceil(need / new_per_week) if new_per_week else None
    test = weeks is not None and weeks <= 4
    return {'do': 'split_test' if test else 'change_and_compare', 'leak': f'{a["step"]} -> {b["step"]}',
            'lost': lost, 'of': a['people'], 'people_for_a_split_test': need, 'weeks_for_a_split_test': weeks}


def report(people, today, first_downloads=None):
    opened = [set().union(*(e.get(n, set()) for n in OPENED | PRACTISED)) for e in people.values()]
    practised = [set().union(*(e.get(n, set()) for n in PRACTISED)) for e in people.values()]
    seen = set().union(*(e.keys() for e in people.values())) if people else set()
    needed = {'onboarding_started', 'practice_done'}
    steps = first_week(people, today)
    new = sum(1 for e in people.values() if any(0 <= (today - d).days < 7 for d in e.get('onboarding_started', ())))
    return {'day': today.isoformat(), 'key': key_numbers(opened, practised, today), 'apple': against_apple(new, first_downloads),
            'opened': people_by_state(opened, today),
            'practised': people_by_state(practised, today), 'practice_return': return_rates(practised, today),
            'first_week': steps, 'new_this_week': new, 'today': today_work(steps, new, sorted(needed - seen))}


if __name__ == '__main__':
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument('--day', type=date.fromisoformat, required=True, help='the last complete day')
    a.add_argument('--first-downloads', type=int, help="Apple's count for the same seven days")
    args, out = a.parse_args(), {}
    result = report(read_export(sys.stdin, left_out=out), args.day, args.first_downloads)
    result['left_out'] = {k: len(v) for k, v in out.items()}
    print(json.dumps(result, indent=1))
