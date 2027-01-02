"""Server record of the four Buddhist practices: notice / sit / good / precepts.

Owner directive 2027-01-02: the app tracks awareness (aware), sitting
(minutes), kind acts (deeds) and the five precepts, so those numbers must
live on the server, feed personalisation, and reach Manager learning /
ManagerBench. Until now they stayed in on-device UserDefaults
(PracticeLog) and only a practice *kind* reached Mixpanel.

Numbers and codes only, never free text. Owner is the pseudonymous
subject from http_api.subject(). One row per owner per day; the phone
sends its full recent window and the latest snapshot wins, so retries
and backfills are idempotent.

Export for learning / ManagerBench:
    python -m models.manager.product.practice_store /private/cases.db.practice.sqlite
"""
import json
import re
import sqlite3
import sys
import time
from contextlib import closing

DAY = re.compile(r'^\d{4}-\d{2}-\d{2}$')
MAX_DAYS = 400


def _whole(value, low, high, name):
    if value is None:
        return None
    if type(value) is not int or not low <= value <= high:
        raise ValueError(name)
    return value


def clean_days(body):
    """Validate the phone payload: {'days': {'YYYY-MM-DD': {...}}, 'source': str}."""
    if not isinstance(body, dict) or set(body) - {'days', 'source'}:
        raise ValueError('unknown field')
    days = body.get('days')
    if not isinstance(days, dict) or not days or len(days) > MAX_DAYS:
        raise ValueError('days')
    source = body.get('source', 'ios')
    if source not in ('ios', 'test'):
        raise ValueError('source')
    rows = []
    for day, entry in sorted(days.items()):
        if not DAY.match(day) or not isinstance(entry, dict):
            raise ValueError('day')
        if set(entry) - {'aware', 'deeds', 'minutes', 'precepts'}:
            raise ValueError('unknown day field')
        precepts = entry.get('precepts') or {}
        if not isinstance(precepts, dict) or set(precepts) - {'0', '1', '2', '3', '4'} \
                or any(type(v) is not bool for v in precepts.values()):
            raise ValueError('precepts')
        rows.append({
            'day': day,
            'aware': _whole(entry.get('aware'), 0, 999, 'aware'),
            'deeds': _whole(entry.get('deeds'), 0, 999, 'deeds'),
            'minutes': _whole(entry.get('minutes'), 0, 1440, 'minutes'),
            'precepts_kept': sum(1 for v in precepts.values() if v) if precepts else None,
            'precepts_answered': len(precepts) if precepts else None,
            'precepts_detail': ''.join(
                '1' if precepts.get(str(i)) is True else '0' if precepts.get(str(i)) is False else '-'
                for i in range(5)) if precepts else None,
        })
    return source, rows


class PracticeStore:
    def __init__(self, path):
        self.path = str(path)

    def _db(self):
        db = sqlite3.connect(self.path, timeout=10)
        db.execute('''CREATE TABLE IF NOT EXISTS practice_days (
            owner TEXT NOT NULL, day TEXT NOT NULL,
            aware INTEGER, deeds INTEGER, minutes INTEGER,
            precepts_kept INTEGER, precepts_answered INTEGER, precepts_detail TEXT,
            source TEXT NOT NULL, updated_at REAL NOT NULL,
            PRIMARY KEY (owner, day))''')
        return db

    def upsert(self, owner, body, at=None):
        if not owner:
            raise ValueError('owner')
        source, rows = clean_days(body)
        at = time.time() if at is None else at
        with closing(self._db()) as db, db:
            db.executemany(
                '''INSERT INTO practice_days VALUES (?,?,?,?,?,?,?,?,?,?)
                   ON CONFLICT(owner, day) DO UPDATE SET
                     aware=excluded.aware, deeds=excluded.deeds, minutes=excluded.minutes,
                     precepts_kept=excluded.precepts_kept,
                     precepts_answered=excluded.precepts_answered,
                     precepts_detail=excluded.precepts_detail,
                     source=excluded.source, updated_at=excluded.updated_at''',
                [(owner, r['day'], r['aware'], r['deeds'], r['minutes'], r['precepts_kept'],
                  r['precepts_answered'], r['precepts_detail'], source, at) for r in rows])
        return {'stored_days': len(rows), 'latest_day': rows[-1]['day']}

    def summary(self, owner, days=28):
        """Recent progress for personalisation and read-back verification."""
        with closing(self._db()) as db:
            rows = db.execute(
                '''SELECT day, aware, deeds, minutes, precepts_kept, precepts_answered
                   FROM practice_days WHERE owner = ? ORDER BY day DESC LIMIT ?''',
                (owner, days)).fetchall()
        rows.reverse()
        def total(i):
            return sum(r[i] or 0 for r in rows)
        return {
            'days_recorded': len(rows),
            'aware_total': total(1), 'deeds_total': total(2), 'minutes_total': total(3),
            'precepts_kept_total': total(4), 'precepts_answered_total': total(5),
            'recent': [{'day': r[0], 'aware': r[1], 'deeds': r[2], 'minutes': r[3],
                        'precepts_kept': r[4], 'precepts_answered': r[5]} for r in rows],
        }

    def delete(self, owner):
        with closing(self._db()) as db, db:
            db.execute('DELETE FROM practice_days WHERE owner = ?', (owner,))
        return True


def export_jsonl(path, out=None):
    """ManagerBench / post-training projection: one JSON object per owner-day."""
    out = out or sys.stdout
    store = PracticeStore(path)
    with closing(store._db()) as db:
        rows = db.execute(
            '''SELECT owner, day, aware, deeds, minutes, precepts_kept,
                      precepts_answered, precepts_detail, source, updated_at
               FROM practice_days ORDER BY owner, day''').fetchall()
    for r in rows:
        out.write(json.dumps({
            'kind': 'practice_day', 'owner': r[0], 'day': r[1],
            'notice_aware': r[2], 'sit_minutes': r[4], 'good_deeds': r[3],
            'precepts_kept': r[5], 'precepts_answered': r[6], 'precepts_detail': r[7],
            'source': r[8], 'updated_at': r[9],
        }, ensure_ascii=False) + '\n')
    return len(rows)


if __name__ == '__main__':
    export_jsonl(sys.argv[1])
