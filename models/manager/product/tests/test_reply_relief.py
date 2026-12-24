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
    counts = export(learning.path, str(out), now=30.0)
    assert counts == {'samples': 3, 'labelled': 2, 'better': 1, 'same': 0, 'worse': 1,
                      'people': 2, 'skipped_invalid': 0, 'is_synthetic': False}
    rows = [json.loads(l) for l in open(out, encoding='utf-8')]
    assert [r['relief'] for r in rows] == ['better', 'worse']
    # Default export is outcome-only: no message, no reply, no store pseudonym.
    # The store's sample id never leaves the store either: ids are local to this export.
    assert rows[0] == {'id': 'r1', 'person': 'p1', 'relief': 'better', 'tags': ['lang'],
                       'at': 10.0, 'labelled_at': 20.0}
    assert a not in out.read_text() and b not in out.read_text()
    assert rows[1]['person'] == 'p2'
    assert 'o1' not in out.read_text() and 'm1' not in out.read_text()


def test_export_of_a_missing_store_is_all_zero(tmp_path):
    from models.manager.product.export_relief_pairs import export
    counts = export(str(tmp_path / 'none.jsonl'), str(tmp_path / 'out.jsonl'))
    assert counts['samples'] == 0 and counts['labelled'] == 0


def test_export_skips_rows_past_retention(tmp_path):
    from models.manager.product.export_relief_pairs import export
    from models.manager.product.learning_store import RETENTION_SECONDS
    learning = LearningStore(str(tmp_path / 'l.jsonl'))
    old = learning.append('o1', 'm1', 'r1', [], at=1000.0)
    learning.record_outcome('o1', old, 'better', at=1001.0)
    counts = export(learning.path, str(tmp_path / 'out.jsonl'), now=1000.0 + RETENTION_SECONDS + 1)
    assert counts['samples'] == 0 and counts['labelled'] == 0


def test_export_refuses_to_overwrite_its_input(tmp_path):
    import pytest
    from models.manager.product.export_relief_pairs import export
    learning = LearningStore(str(tmp_path / 'l.jsonl'))
    learning.append('o1', 'm1', 'r1', [])
    with pytest.raises(ValueError):
        export(learning.path, learning.path)
    assert len(_rows(learning.path)) == 1


def test_concurrent_answers_keep_exactly_one(tmp_path):
    import threading
    learning = LearningStore(str(tmp_path / 'l.jsonl'))
    sid = learning.append('o1', 'hi', 'ok', [])
    results = []
    barrier = threading.Barrier(8)

    def answer(value):
        barrier.wait()
        results.append((value, learning.record_outcome('o1', sid, value)))

    threads = [threading.Thread(target=answer, args=(v,))
               for v in ['better', 'worse', 'same', 'better', 'worse', 'same', 'better', 'worse']]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    winners = [v for v, ok in results if ok]
    assert len(winners) == 1
    assert _rows(learning.path)[0]['outcome']['relief'] == winners[0]


def _raw_store(tmp_path, rows):
    path = tmp_path / 'l.jsonl'
    path.write_text(''.join(json.dumps(r) + '\n' for r in rows), encoding='utf-8')
    return str(path)


def test_export_fails_closed_on_bad_times_and_missing_owner(tmp_path):
    from models.manager.product.export_relief_pairs import export
    ok = {'id': 'a' * 32, 'owner': 'o1', 'message': 'm', 'reply': 'r', 'tags': [], 'at': 100.0,
          'outcome': {'relief': 'better', 'at': 110.0}}
    bad = [
        dict(ok, id='b' * 32, at=200.0, outcome={'relief': 'same', 'at': 210.0}),    # sample in the future
        dict(ok, id='c' * 32, outcome={'relief': 'same', 'at': 90.0}),              # answered before the reply
        dict(ok, id='d' * 32, outcome={'relief': 'same', 'at': 160.0}),             # answered in the future
        dict(ok, id='e' * 32, at='soon'),                                           # malformed time
        dict(ok, id='f' * 32, at=float('nan')),                                     # non-finite time
        dict({k: v for k, v in ok.items() if k != 'owner'}, id='0' * 32),           # no owner
    ]
    path = _raw_store(tmp_path, [ok] + bad)
    counts = export(path, str(tmp_path / 'out.jsonl'), now=150.0)
    assert counts['labelled'] == 1 and counts['skipped_invalid'] == 6
    assert [json.loads(l)['relief'] for l in open(tmp_path / 'out.jsonl')] == ['better']


def test_export_has_no_text_option(tmp_path):
    import inspect
    from models.manager.product import export_relief_pairs
    assert 'with_text' not in inspect.signature(export_relief_pairs.export).parameters


def test_export_skips_oversized_integer_times_without_truncating_output(tmp_path):
    from models.manager.product.export_relief_pairs import export
    huge = {'id': 'a' * 32, 'owner': 'o1', 'tags': [], 'at': 10 ** 400,
            'outcome': {'relief': 'better', 'at': 10 ** 400}}
    path = _raw_store(tmp_path, [huge])
    counts = export(path, str(tmp_path / 'out.jsonl'), now=150.0)
    assert counts['labelled'] == 0 and counts['skipped_invalid'] == 1
