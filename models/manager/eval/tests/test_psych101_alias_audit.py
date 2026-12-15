import json
from dataclasses import replace

import pytest

from models.manager.eval import psych101_alias_audit as audit
from models.manager.eval.psych101_blind_sequence import inputs, prompt
from models.manager.eval.psych101_choice_bench import cases_from_rows


def cases():
    return cases_from_rows([
        dict(participant=f'secret{i}', experiment=f'experiment{i}/task',
             text='private question ' + ' '.join('<<' + v + '>>' for v in values))
        for i, values in enumerate(['xyxy', 'xyxz', 'xyzw', 'xx'])
    ], n=4)


def test_render_changes_labels_only():
    assert audit.cd_prompt('BAA') == prompt('BAA').removesuffix('B A A') + 'D C C'
    for bad in ['A', 'ABC', 'BC', 'AB' * 13, '']:
        with pytest.raises(ValueError):
            audit.cd_prompt(bad)


def test_fallback_uses_transition():
    # A->B, ends in A. The model always chooses the first letter.
    row = audit.decide('ABA', [.95, .05], [.6, .4])
    assert row.flipped and row.fixed_first and not row.fixed_second
    assert row.pooled == 0 and row.routed == 1
    assert row.tv == pytest.approx(.55)


def test_stable_model_not_overridden():
    row = audit.decide('ABA', [.95, .05], [.1, .9])
    assert not row.flipped and row.routed == 0
    assert not row.fixed_first and not row.fixed_second
    assert row.tv == pytest.approx(.05)


def test_ties_after_decoding():
    row = audit.decide('AB', [.5, .5], [.5, .5])
    assert row.routed == 0 and not row.flipped
    assert row.ties_normal and row.ties_reverse and row.ties_pooled


@pytest.mark.parametrize(('key', 'expected'), [('AB', 1), ('ABA', 1), ('ABAA', 0), ('ABBAABA', 1)])
def test_transition(key, expected):
    assert audit.transition(key) == expected


@pytest.mark.parametrize('wrong', [[True, 0], [1, 1], [0.9], [float('nan'), .2]])
def test_invalid(wrong):
    with pytest.raises(ValueError):
        audit.decide('AB', wrong, [.4, .6])


def test_paired_report():
    rows = cases()
    assert audit.binary_keys(rows) == ['ABA', 'BAB']
    ab = {k: [1 / len(set(k))] * len(set(k)) for k in inputs(rows)}
    cd = {'ABA': [.95, .05], 'BAB': [.6, .4]}
    result = audit.measure(rows, ab, cd)
    assert result['n'] == 2 and result['outside'] == 1 and result['studies'] == 2
    assert result['transition'] == 1 and result['unique'] == 1
    assert result['CD']['flips'] == result['CD']['fallback'] == 2
    assert result['CD']['routed'] == 1 and result['CD']['pooled'] == 0
    assert result['pooled_changed'] == 0 and result['routed_changed'] == 2
    assert result['comparison']['route_pool']['delta'] == .5
    assert result['comparison']['stability']['delta'] == -1
    assert not result['passes']
    assert 'secret' not in json.dumps(result)
    assert 'private' not in json.dumps(result)
    with pytest.raises(ValueError):
        audit.measure(rows, ab, {'ABA': [.95, .05]})
    with pytest.raises(ValueError):
        audit.measure(rows, ab, dict(cd, AA=[1]))
    with pytest.raises(ValueError):
        audit.measure([replace(c, gold_choice='') for c in rows], ab, cd)
    with pytest.raises(ValueError):
        audit.measure(rows + rows[:1], ab, cd)
