import json
import random
import sqlite3
import time

from models.manager.product import bandit
from models.manager.product.replay import ips, logged, report

E = [{'id': 'a', 'kind': 'reflection'}, {'id': 'b', 'kind': 'action'}, {'id': 'c', 'kind': 'humor'}]
S = {'a': 5, 'b': 5, 'c': 5}


def test_propensities_are_valid_and_floor_holds():
    rng = random.Random(1)
    for _ in range(30):
        cid, p, d = bandit.choose(E, S, {}, set(), rng=rng)
        assert 1e-3 <= p <= 1 and abs(sum(d['p_thompson'].values()) - 1) < 1e-9


def test_explore_slot_rate_is_fixed():
    rng = random.Random(2)
    n = sum(bandit.choose(E, S, {}, set(), rng=rng, mc=20)[2]['explored'] for _ in range(2000))
    assert 0.07 < n / 2000 < 0.13


def test_beta_posterior_moves_with_own_outcomes():
    a0 = bandit.posterior({}, 'action', 0.5)
    a1 = bandit.posterior({'action': (6, 0)}, 'action', 0.5)
    assert a1[0] - a0[0] == 6 and a1[1] == a0[1]
    rng = random.Random(3)
    wins = sum(bandit.choose(E, S, {'action': (20, 0), 'reflection': (0, 20), 'humor': (0, 20)}, set(), rng=rng, explore=0, mc=50)[0] == 'b' for _ in range(100))
    assert wins > 90


def test_recency_penalty_demotes_recent_kind():
    rng = random.Random(4)
    ks = {'action': (6, 4), 'reflection': (6, 4), 'humor': (6, 4)}
    p_plain = bandit.choose(E, S, ks, set(), rng=rng, explore=0, mc=2000)[2]['p_thompson']['b']
    p_recent = bandit.choose(E, S, ks, {'action'}, rng=rng, explore=0, mc=2000)[2]['p_thompson']['b']
    assert p_recent < p_plain - 0.1


def _db(path, cases):
    db = sqlite3.connect(path)
    db.execute('CREATE TABLE cases(subject TEXT, id TEXT, body TEXT)')
    for i, c in enumerate(cases):
        db.execute('INSERT INTO cases VALUES (?,?,?)', ('s', str(i), json.dumps(c)))
    db.commit()
    db.close()


def _case(chosen, b, y, scores):
    t = time.time() - 4000
    ev = ['notification_delivered'] + (['responded'] if y else [])
    return {'send': True, 'chosen': {'id': chosen, 'kind': 'action'}, 'decision_point_at': t,
            'outcome_window_end': t + 1800,
            'candidates': [{'id': i, 'kind': 'action', 'text': 'x'} for i in scores],
            'selection': {'method': 'twin_sim', 'propensity': b, 'twin_sim_scores': scores,
                          'eligibility': {i: True for i in scores}},
            'observations': [{'event': e, 'observed_at': t + 5, 'in_window': True} for e in ev]}


def test_replay_ips_clips_at_10_and_skips_rows_without_propensity(tmp_path):
    p = str(tmp_path / 'c.db')
    no_b = _case('a', 0.5, 1, {'a': 8, 'b': 2})
    no_b['selection'].pop('propensity')
    _db(p, [_case('a', 0.5, 1, {'a': 8, 'b': 2}), _case('a', 0.05, 1, {'a': 8, 'b': 2}), no_b])
    rows = list(logged(p))
    assert len(rows) == 2
    r = report(rows)
    assert r['greedy_twin']['n'] == 2
    # greedy picks 'a' (w=1/0.5=2 and 1/0.05=20 -> clipped to 10): clip_rate 0.5
    assert r['greedy_twin']['clip_rate'] == 0.5
    assert r['greedy_twin']['ips'] == round((2 + 10) / 2, 4)
