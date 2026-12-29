"""Scored data must not be visible to a choice predictor."""
from dataclasses import FrozenInstanceError, replace
import random

import pytest

from models.manager.eval import psych101_choice_bench as bench


def case(final='novel', history=('A', 'B'), participant='hidden-subject'):
    text = 'question ' + ' '.join(f'<<{word}>>' for word in (*history, final))
    return bench.cases_from_rows([
        dict(experiment='hidden-study', participant=participant, text=text)
    ], n=1)[0]


def test_random_never_uses_the_only_target_in_a_study():
    row = case(history=('before',))
    assert bench.baseline_predictions([row])['uniform_random'] == ['before']


def test_random_only_uses_distinct_visible_choices_in_first_seen_order():
    rows = [case('unseen', (' Z ', 'z', 'A  B', 'a b'), participant=str(i)) for i in range(12)]
    rng = random.Random(101)
    expected = [rng.choice(['z', 'a b']) for _ in rows]
    assert bench.baseline_predictions(rows, seed=101)['uniform_random'] == expected
    changed = [replace(c, gold_choice=str(i), experiment=str(i)) for i, c in enumerate(rows)]
    assert bench.baseline_predictions(changed, seed=101)['uniform_random'] == expected


def test_own_final_choice_cannot_break_a_tie_between_peers():
    held = case('b')
    peers = [case('a', participant='1'), case('b', participant='2')]
    for own in ('a', 'b', 'c'):
        rows = [replace(held, gold_choice=own), *peers]
        assert bench.baseline_predictions(rows)['population_mode'][0] == 'a'


def test_hidden_fields_absent_and_forecasts_unchanged_when_hidden_fields_change():
    calls = []

    def adapter(value):
        calls.append(value)
        return 'a'

    a = case('a')
    b = replace(a, gold_choice='b', participant='changed', case_id='changed',
                source='changed', experiment='changed', is_synthetic=True)
    outputs = [bench.run_psych101_benchmark([row], {'model': adapter}, n_boot=10)
               for row in (a, b)]
    assert [s['arms']['model']['accuracy'] for s in outputs] == [1.0, 0.0]
    assert calls[0] == calls[1]
    assert calls[0].context == a.context
    for key in ('gold_choice', 'case_id', 'experiment', 'source', 'participant', 'is_synthetic',
                'n_choices', '__dict__'):
        assert not hasattr(calls[0], key)


def test_mutation_is_isolated_from_truth_and_later_predictors():
    row = case('a')
    before = replace(row)
    received = []

    def mutate(view):
        received.append(view)
        object.__setattr__(view, 'context', 'modified')
        return 'b'

    def other(view):
        received.append(view)
        return 'a' if view.context == before.context else 'b'

    result = bench.run_psych101_benchmark([row], {'one': mutate, 'two': other}, n_boot=10)
    assert row == before
    assert received[0] is not received[1]
    with pytest.raises(FrozenInstanceError):
        received[1].context = 'modified'
    assert result['arms']['one']['accuracy'] == 0.0
    assert result['arms']['two']['accuracy'] == 1.0


def test_adapter_cannot_rewrite_scored_rows_through_caller_list():
    rows = [case('a')]

    def replace_input(_):
        rows[0] = case('b')
        return 'b'

    report = bench.run_psych101_benchmark(rows, {'model': replace_input}, n_boot=10)
    assert report['arms']['model']['accuracy'] == 0.0
    assert report['arms']['model']['failure_traces'][0]['gold_choice'] == 'a'


def test_receipt_does_not_assume_first_choice_is_strongest(monkeypatch):
    rows = [dict(experiment='study', participant='1', text='<<a>> <<b>> <<b>>')]
    monkeypatch.setattr(bench, 'fetch_sample_rows', lambda: (rows, {}))
    report = bench.build_receipt(n=1, seed=0)
    assert report['strongest_baseline']['name'] == 'uniform_random'
    assert 'uniform_random' in report['gate']
    assert 'first_choice_repeat' not in report['gate']
    assert report['baseline_protocol']['uniform_random'] == 'visible_distinct_prior_choices_v2'


def test_no_win_claim_for_one_family_even_with_perfect_predictions():
    rows = [replace(case('A', ('B',), str(i)), experiment=f'frey2017_{i}/study') for i in range(3)]
    arm = bench.run_psych101_benchmark(rows, {'fixed': lambda _: 'A'}, n_boot=10)['arms']['fixed']
    assert arm['accuracy'] == 1
    assert arm['paired']['first_choice_repeat'] == {'delta': 1, 'families': 1, 'ci95': None}
    assert not arm['beats']['first_choice_repeat']


def test_different_family_sizes_keep_the_paired_denominator():
    rows = [replace(case('A', ('B',), str(i)), experiment='study1/a') for i in range(10)]
    rows.append(replace(case('B', ('B',)), experiment='study2/b'))
    arm = bench.run_psych101_benchmark(rows, {'fixed': lambda _: 'A'}, n_boot=10)['arms']['fixed']
    pair = arm['paired']['first_choice_repeat']
    assert pair['families'] == 2 and pair['ci95'] == [-1, 1]
    assert pair['delta'] == pytest.approx(9 / 11)
    assert not arm['beats']['first_choice_repeat']
    rows[-1] = replace(rows[-1], gold_choice='A')
    fixed = bench.run_psych101_benchmark(rows, {'fixed': lambda _: 'A'}, n_boot=10)['arms']['fixed']
    assert fixed['beats']['first_choice_repeat']


def test_invalid_predictions_cannot_certify_a_win():
    rows = [replace(case('A', ('B',), str(i)), experiment=f'study{i}') for i in range(10)]
    outputs = iter([None] + ['A'] * 9)
    arm = bench.run_psych101_benchmark(rows, {'incomplete': lambda _: next(outputs)}, n_boot=10)['arms']['incomplete']
    assert arm['paired']['first_choice_repeat']['ci95'][0] > 0
    assert not arm['beats']['first_choice_repeat']


def test_last_choice_uses_order_including_repeated_labels_and_prevents_false_win():
    assert bench.baseline_predictions([case('B', ('A', 'B', ' a '))])['last_choice_repeat'] == ['a']
    rows = [replace(case('B'), experiment=f'study{i}') for i in range(2)]
    arm = bench.run_psych101_benchmark(rows, {'fixed': lambda _: 'B'}, n_boot=10)['arms']['fixed']
    assert arm['beats']['first_choice_repeat']
    assert arm['paired']['last_choice_repeat']['ci95'] == [0, 0]
    assert not arm['beats']['last_choice_repeat']


def test_all_misses_counted_even_when_preview_is_capped():
    rows = [replace(case(), is_synthetic=True)] + [case(participant=str(i)) for i in range(50)]
    arm = bench.run_psych101_benchmark(rows, {'invalid': lambda _: None}, n_boot=10)['arms']['invalid']
    assert arm['failure_count'] == arm['invalid_outputs'] == 51
    assert len(arm['failure_traces']) == 50
    assert arm['failure_traces'][0]['is_synthetic']
    with pytest.raises(ValueError):
        bench.failure_traces(rows, ['wrong'] * 50)


def test_history_gate_requires_a_family_interval_even_when_all_references_lose():
    from models.manager.eval.psych101_history_model import summarize

    rows = [case(str(i), participant=str(i)) for i in range(2)]
    preds = ['0', '1']
    assert not summarize(rows, preds)['passed_history_gate']
    rows[1] = replace(rows[1], experiment='other')
    result = summarize(rows, preds)
    assert result['passed_history_gate']
    assert result['paired']['last_choice_repeat']['ci95'] == [1, 1]
