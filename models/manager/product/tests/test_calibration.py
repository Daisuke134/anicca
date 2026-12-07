import json
import sqlite3
import time

from models.manager.product.calibration import rows, summarize


def _db(path, cases):
    db = sqlite3.connect(path)
    db.execute('CREATE TABLE cases(subject TEXT, id TEXT, body TEXT)')
    for i, c in enumerate(cases):
        db.execute('INSERT INTO cases VALUES (?,?,?)', ('s', str(i), json.dumps(c)))
    db.commit()
    db.close()


def case(score, events, mem=0, method='twin_sim', now=None):
    t = (now or time.time()) - 4000
    return {'send': True, 'chosen': {'id': 'a'}, 'decision_point_at': t, 'outcome_window_end': t + 1800,
            'selection': {'method': method, 'twin_sim_scores': {'a': score}, 'twin_memory_count': mem},
            'observations': [{'event': e, 'observed_at': t + 10, 'in_window': True} for e in events]}


def test_pairs_predicted_with_actual_and_splits_by_memory(tmp_path):
    p = str(tmp_path / 'c.db')
    _db(p, [case(8, ['notification_delivered', 'responded'], mem=2),
            case(8, ['notification_delivered'], mem=0),          # silent -> 0.0
            case(2, ['notification_delivered', 'skipped']),       # 0.0
            case(5, ['notification_delivered', 'notification_opened']),  # 0.5
            case(9, ['notification_delivered', 'responded'], method='weighted_draw')])  # excluded
    s = summarize(rows(p))
    assert s['overall']['n'] == 4
    assert s['with_memories']['n'] == 1 and s['no_memories']['n'] == 3
    assert s['by_predicted_bin']['8-10']['n'] == 2


def test_open_window_and_unconfirmed_excluded(tmp_path):
    p = str(tmp_path / 'c.db')
    c = case(8, ['notification_delivered'])
    c['decision_point_at'] = time.time()  # window still open
    c2 = case(8, [])                       # delivery unconfirmed
    _db(p, [c, c2])
    assert summarize(rows(p))['overall']['n'] == 0
