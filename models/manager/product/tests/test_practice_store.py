"""notice/sit/good/precepts must reach the DB and the elder prompt.

Owner directive 2027-01-02: the four practices were on-device only.
"""
import io

from models.manager.product.elder_plan import clean_known, prompt
from models.manager.product.practice_store import PracticeStore, export_jsonl

DAY = {'aware': 3, 'deeds': 1, 'minutes': 20,
       'precepts': {'0': True, '1': True, '2': True, '3': True, '4': False}}


def test_upsert_summary_export_and_delete(tmp_path):
    store = PracticeStore(tmp_path / 'practice.sqlite')
    assert store.upsert('a', {'days': {'2027-01-02': DAY}})['stored_days'] == 1
    # Idempotent retry / backfill overwrites the same day.
    store.upsert('a', {'days': {'2027-01-02': dict(DAY, aware=5)}})
    summary = store.summary('a')
    assert summary['days_recorded'] == 1
    assert summary['aware_total'] == 5
    assert summary['minutes_total'] == 20
    assert summary['deeds_total'] == 1
    assert summary['precepts_kept_total'] == 4
    out = io.StringIO()
    assert export_jsonl(store.path, out) == 1
    assert '"notice_aware": 5' in out.getvalue()
    store.delete('a')
    assert store.summary('a')['days_recorded'] == 0


def test_rejects_free_text_and_bad_numbers(tmp_path):
    store = PracticeStore(tmp_path / 'practice.sqlite')
    for body in ({'days': {'2027-01-02': {'aware': 'lots'}}},
                 {'days': {'2027-01-02': {'note': 'hello'}}},
                 {'days': {'not-a-day': DAY}}):
        try:
            store.upsert('a', body)
        except ValueError:
            pass
        else:
            raise AssertionError(body)


def _known(progress):
    return clean_known({
        'language': 'en', 'worry': None, 'level': None, 'place': None,
        'day': 10, 'told': [], 'precepts': [5, 5, 5], 'hard': False,
        'utc_offset': 540, 'practised': [], 'bells': [], 'progress': progress})


def test_progress_personalises_the_elder_prompt():
    alive = {'aware_7d': 21, 'deeds_7d': 7, 'minutes_7d': 210,
             'precepts_kept_7d': 35, 'aware_streak': 7, 'sit_streak': 7,
             'deeds_streak': 7, 'precepts_streak': 7}
    quiet = {k: 0 for k in alive}
    assert prompt(_known(alive)) == prompt(_known(alive))  # same in, same out
    assert prompt(_known(alive)) != prompt(_known(quiet))  # different person, different plan input
    assert '"aware_7d": 21' in prompt(_known(alive))
