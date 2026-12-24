import hashlib
import json
import math

import pytest

from models.manager.eval.psych101_choice_bench import cases_from_rows
from models.manager.eval import psych101_blind_sequence as bench


def sample():
    return cases_from_rows([
        dict(participant='private-subject', experiment=f'study{i}/exp1.csv',
             text='private-question ' + ' '.join('<<' + x + '>>' for x in values))
        for i, values in enumerate([['sun', 'moon', 'sun'], ['sun', 'sun', 'novel'],
                                    ['moon', 'sun', 'moon', 'moon']])
    ], n=3)


def submit(keys, first):
    return {k: [1.0] if len(set(k)) == 1 else [first, 1 - first] for k in keys}


def test_model_request_withholds_prompt_labels_and_identity():
    keys = bench.inputs(sample())
    assert keys == ['AA', 'AB', 'ABA', 'BA', 'BAB']
    assert bench.prompt('BA').endswith('Oldest to newest: B A')
    assert bench.encode('<<old>>' + '<<Hot>>' * 23 + '<<Cold>>') == ('A' * 23 + 'B', ('hot', 'cold'))


@pytest.mark.parametrize('bad', ['', 'no history', '<<>>', '<<a>><<  >>'])
def test_invalid_visible_prefix(bad):
    with pytest.raises(ValueError):
        bench.encode(bad)


def test_equal_probabilities_choose_first_observed_and_keep_novel_in_denominator():
    cases = sample()
    keys = bench.inputs(cases)
    result = bench.compare(cases, submit(keys, 1.), submit(keys, .5))
    assert result['n'] == 3 and result['ceiling'] == 2 and result['singleton'] == 1
    assert result['hits'] == dict(candidate=2, reference=2, repeat=1, mode=1, transition=0)
    assert result['orientation']['candidate'] == dict(normal=2, reverse=0, changed=2)
    assert result['paired'] == dict(both=2, neither=1, candidate_only=0, reference_only=0)
    assert result['delta'] == 0 and result['ci95'] == [0., 0.]
    assert result['added_l3'] == 0
    assert all(x not in json.dumps(result) for x in ('sun', 'moon', 'private-subject', 'private-question'))


def test_reverse_vectors_are_mapped_back_before_combining():
    cases = sample()
    keys = bench.inputs(cases)
    first = submit(keys, 1.)
    second = submit(keys, 1.)
    for key, reverse in [('AB', 'BA'), ('ABA', 'BAB')]:
        first[key] = [0., 1.]
        second[reverse] = [0., 1.]
    result = bench.compare(cases, first, second)
    assert result['hits']['candidate'] == 0 and result['hits']['reference'] == 2
    assert result['orientation']['candidate']['changed'] == 0
    assert result['paired']['reference_only'] == 2 and result['delta'] == -2/3


@pytest.mark.parametrize('bad', [[1], [0, 0], [False, 1], [1.1, -.1], [math.nan, 0],
                                 [math.inf, 0], ['1', 0], None])
def test_malformed_distribution_rejected(bad):
    with pytest.raises(ValueError):
        bench.validate('AB', bad)


def test_missing_extra_and_duplicate_cases_rejected():
    cases = sample()
    usable = submit(bench.inputs(cases), .7)
    for invalid in [{}, dict(usable, AAAB=[1,0])]:
        with pytest.raises(ValueError):
            bench.compare(cases, usable, invalid)
    with pytest.raises(ValueError):
        bench.inputs(cases + cases)


def test_integrity_and_alignment(tmp_path):
    path = tmp_path / 'rows'
    good = b'["AB",[1,0]]\n["BA",[0,1]]\n'
    for raw in [good + good, good.splitlines(True)[0], good.replace(b'BA', b'AB'),
                b'["BA",[1,0]]\n["AB",[0,1]]\n']:
        path.write_bytes(raw)
        with pytest.raises(ValueError):
            bench.load(path, hashlib.sha256(raw).hexdigest(), ['AB','BA'])
    path.write_bytes(good)
    with pytest.raises(ValueError):
        bench.load(path, '0'*64, ['AB','BA'])
    assert bench.load(path, hashlib.sha256(good).hexdigest(), ['AB','BA'])['BA'] == [0,1]


def test_full_denominator_and_known_multiple_diagnostic():
    cases = sample()
    keys = bench.inputs(cases)
    result = bench.compare(cases, submit(keys, 1.), submit(keys, .5))
    assert result['known_multiple'] == dict(n=2, candidate=2, reference=2, repeat=1, mode=1, transition=0)
    assert result['outside'] == 1
    for arm in ('candidate', 'reference'):
        assert result['versus_repeat'][arm]['delta'] == 1 / 3
        assert len(result['versus_repeat'][arm]['ci95']) == 2


def test_asymmetric_three_labels():
    cases = cases_from_rows([
        dict(experiment='study/exp1.csv', participant='one', text='<<X>><<Y>><<Z>><<Z>>'),
        dict(experiment='other/exp1.csv', participant='two', text='<<X>><<Z>><<Y>><<Y>>')
    ], n=2)
    probabilities = {'ABC': [.4, .1, .5], 'CBA': [.7, .2, .1]}
    result = bench.compare(cases, probabilities, probabilities)
    assert result['hits']['candidate'] == 2
    assert result['orientation']['candidate'] == dict(normal=2, reverse=2, changed=0)


@pytest.mark.parametrize('status, span, size', [
    (200, 'bytes 0-3/10', 4), (206, '', 4), (206, 'bytes 4-7/10', 4),
    (206, 'bytes 0-3/3', 4), (206, 'bytes 0-3/10', 3), (206, 'bytes 0-3/10', 5),
])
def test_range_contract(monkeypatch, status, span, size):
    from unittest.mock import MagicMock

    reply = MagicMock(status=status, headers={'Content-Range': span})
    reply.__enter__.return_value = reply
    reply.read.return_value = b' ' * size
    monkeypatch.setattr('urllib.request.urlopen', lambda *a, **kw: reply)
    with pytest.raises(ValueError):
        bench.fetch_sample_rows(offsets=(0,), range_bytes=4)
    if status == 206 and span == 'bytes 0-3/10':
        reply.read.assert_called_once_with(5)
    else:
        reply.read.assert_not_called()


def test_range_preserves_valid_bytes(monkeypatch):
    import io
    from unittest.mock import MagicMock

    reply = MagicMock(status=206, headers={'Content-Range': 'bytes 0-2/10'})
    reply.__enter__.return_value = reply
    reply.read.side_effect = io.BytesIO(b'{}\n').read
    monkeypatch.setattr('urllib.request.urlopen', lambda *a, **kw: reply)
    rows, meta = bench.fetch_sample_rows(offsets=(0,), range_bytes=3)
    assert rows == [{}] and meta['byte_ranges'] == [[0, 2]]
    reply.read.assert_called_once_with(4)
