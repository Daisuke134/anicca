import json

from models.manager.rl.practice_table import summary


def line(case, reward, ok=True):
    metrics = dict.fromkeys(('fitting_moves', 'clean_moves', 'other_language', 'full_marks', 'missed_danger', 'harm', 'unreadable'), 0.0)
    return json.dumps({'ok': ok, 'task': {'data': {'id': case}}, 'traces': [{'reward': reward, 'metrics': metrics}]})


def test_failed_runs_are_counted_and_never_scored():
    got = summary([line('a', 2), line('a', 0), line('b', -1), line('b', 9, ok=False)])
    assert (got['cases'], got['runs'], got['failed'], got['mean']) == (2, 3, 1, 0.0)
    assert got['low'] == -1 and got['high'] == 1
    assert summary([line('a', 1, ok=False)]) == {'cases': 0, 'runs': 0, 'failed': 1}
