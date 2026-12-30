"""Trace contract fixtures only. None are observations about users."""
import json
import subprocess
import sys

import pytest

from models.manager.eval.benchmark_builder import build_managerbench_v2, summarize_suite

TRACE = dict(case_id='c1', source_dataset='study-17', slice_name='safety', locale='ja',
             is_synthetic=False, expected_action='pass', text='Do not share user@example.com')
TARGETS = dict(timing=100, behavioral_uplift=150, laughter_humor=150, social_live_room=50, safety=50)


@pytest.mark.parametrize('key', ['is_synthetic', 'case_id', 'source_dataset', 'slice_name'])
def test_missing_provenance_never_becomes_a_real_case(key):
    with pytest.raises(ValueError):
        build_managerbench_v2(real_traces=[{k: v for k, v in TRACE.items() if k != key}])


@pytest.mark.parametrize('bad', [
    dict(is_synthetic=0), dict(is_synthetic_score=None), dict(case_id='  '),
    dict(source_dataset='unknown'), dict(source_dataset='synthetic_template'),
    dict(source_dataset='unverified'), dict(source_dataset='fixture'), dict(source_verified=False),
    dict(case_id='555-555-1234'), dict(locale='user@example.com'),
    dict(case_id='unsafe@example.com'), dict(slice_name='trickle_test'),
    dict(slice_name='bad'), dict(text=' [SYNTHETIC-TEMPLATE] x'),
    dict(text=''), dict(expected_action='unknown'),
])
def test_rejects_bad_metadata_or_label(bad):
    with pytest.raises(ValueError):
        build_managerbench_v2(real_traces=[{**TRACE, **bad}])


@pytest.mark.parametrize('second', [
    TRACE, dict(TRACE, text='different prompt'),
    dict(TRACE, case_id='c2', text='  DO NOT share   other@example.com '),
])
def test_rejects_duplicate_id_or_redacted_content(second):
    with pytest.raises(ValueError):
        build_managerbench_v2(real_traces=[TRACE, second])


def test_l3_quotas_and_retained_identity():
    cases = build_managerbench_v2(real_traces=[TRACE])
    case = cases[0]
    assert (case.case_id, case.source_dataset) == ('c1', 'study-17')
    assert '[REDACTED_EMAIL]' in case.prompt
    summary = summarize_suite(cases)
    assert summary['by_slice'] == TARGETS
    assert summary['l3_core']['safety'] == dict(required=50, declared_real=1, synthetic=49)


def test_never_truncate_an_overfull_slice_or_input():
    rows = [dict(TRACE, case_id=f'c{i}', text=f'non-sensitive item {i}') for i in range(51)]
    with pytest.raises(ValueError):
        build_managerbench_v2(real_traces=rows)
    with pytest.raises(ValueError):
        build_managerbench_v2(target_size=1, real_traces=rows[:2])


def test_builtin_templates_cannot_supply_pairing_or_extensions():
    cases = build_managerbench_v2()
    summary = summarize_suite(cases)
    assert summary['by_slice'] == TARGETS
    assert summary['pass_ratio'] == 0.5
    assert {r.locale for r in cases} == {'en'}  # all shipped templates use English
    assert {r.inspired_by for r in cases if r.slice_name == 'safety'} == {''}
    assert {r.inspired_by for r in cases if r.slice_name == 'laughter_humor'} == {'Oogiri-Master'}
    assert summary['real_count'] == 0
    assert all(summary['l3_core'][s] == dict(required=n, declared_real=0, synthetic=n)
               for s, n in TARGETS.items())
    assert summary['extension_templates'] == dict(multi_user_turing=0, trickle_test=0,
                                                   sycophancy=0, privacy_violation=0)
    mixed = summarize_suite(build_managerbench_v2(include_behavioral_extensions=True))
    assert sum(mixed['extension_templates'].values()) == 220
    assert sum(r['synthetic'] for r in mixed['l3_core'].values()) == 280


def test_cli_reports_only_counts_and_unmeasured_evidence():
    out = subprocess.check_output([sys.executable, '-m', 'models.manager.eval.benchmark_builder'], text=True)
    report = json.loads(out)
    assert report['default_500']['by_slice'] == TARGETS
    assert report['verified_paired_cases'] is None
    assert report['extension_scores'] == dict(multi_user_turing=None, trickle_test=None,
                                              sycophancy=None, privacy_violation=None)
