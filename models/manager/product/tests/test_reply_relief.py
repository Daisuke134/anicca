"""Reply relief outcome on consented learning samples (REPLY-RELIEF, 2026-12-24).

Pure store/export tests: no web framework needed.
"""
import json

from models.manager.product.learning_store import LearningStore, RELIEF_VALUES


def _rows(path):
    import os
    if not os.path.exists(path):
        return []
    return [json.loads(l) for l in open(path, encoding='utf-8') if l.strip()]


def test_append_returns_a_sample_id_stored_on_the_row(tmp_path):
    learning = LearningStore(str(tmp_path / 'l.jsonl'))
    sid = learning.append('o1', 'hi', 'ok', [])
    assert isinstance(sid, str) and len(sid) == 32
    assert _rows(learning.path)[0]['id'] == sid


def test_append_still_returns_falsy_when_nothing_is_stored(tmp_path):
    learning = LearningStore(str(tmp_path / 'l.jsonl'))
    assert not learning.append('', 'hi', 'ok', [])
    assert not learning.append('o1', None, 'ok', [])
    assert _rows(learning.path) == []


def test_relief_attaches_once_and_first_answer_stands(tmp_path):
    learning = LearningStore(str(tmp_path / 'l.jsonl'))
    sid = learning.append('o1', 'hi', 'ok', [])
    assert learning.record_outcome('o1', sid, 'better', at=100.0) is True
    assert learning.record_outcome('o1', sid, 'worse', at=101.0) is False
    assert _rows(learning.path)[0]['outcome'] == {'relief': 'better', 'at': 100.0}


def test_relief_is_refused_for_unknown_value_other_owner_or_missing_sample(tmp_path):
    learning = LearningStore(str(tmp_path / 'l.jsonl'))
    sid = learning.append('o1', 'hi', 'ok', [])
    assert RELIEF_VALUES == ('better', 'same', 'worse')
    assert learning.record_outcome('o1', sid, 'great') is False
    assert learning.record_outcome('o2', sid, 'better') is False
    assert learning.record_outcome('o1', 'f' * 32, 'better') is False
    assert 'outcome' not in _rows(learning.path)[0]


def test_delete_removes_outcomes_with_the_person(tmp_path):
    learning = LearningStore(str(tmp_path / 'l.jsonl'))
    sid = learning.append('o1', 'hi', 'ok', [])
    learning.record_outcome('o1', sid, 'same')
    learning.append('o2', 'x', 'y', [])
    learning.delete('o1')
    assert [r['owner'] for r in _rows(learning.path)] == ['o2']


def test_export_keeps_only_labelled_pairs_and_counts_them(tmp_path):
    from models.manager.product.export_relief_pairs import export
    learning = LearningStore(str(tmp_path / 'l.jsonl'))
    a = learning.append('o1', 'm1', 'r1', ['lang'], at=10.0)
    learning.append('o1', 'm2', 'r2', [], at=11.0)
    b = learning.append('o2', 'm3', 'r3', [], at=12.0)
    learning.record_outcome('o1', a, 'better', at=20.0)
    learning.record_outcome('o2', b, 'worse', at=21.0)
    out = tmp_path / 'pairs.jsonl'
    counts = export(learning.path, str(out))
    assert counts == {'samples': 3, 'labelled': 2, 'better': 1, 'same': 0, 'worse': 1,
                      'people': 2, 'is_synthetic': False}
    rows = [json.loads(l) for l in open(out, encoding='utf-8')]
    assert [r['relief'] for r in rows] == ['better', 'worse']
    assert rows[0] == {'id': a, 'person': 'o1', 'message': 'm1', 'reply': 'r1', 'relief': 'better',
                       'tags': ['lang'], 'at': 10.0, 'labelled_at': 20.0}


def test_export_of_a_missing_store_is_all_zero(tmp_path):
    from models.manager.product.export_relief_pairs import export
    counts = export(str(tmp_path / 'none.jsonl'), str(tmp_path / 'out.jsonl'))
    assert counts['samples'] == 0 and counts['labelled'] == 0
