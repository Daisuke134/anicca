"""R-19 protocol tests only. All fixtures are fabricated, never promotion evidence."""
import math

import pytest

from models.manager.eval import promotion_gate, sealed_bench
from models.manager.eval.l4_release_checks import evaluate_l4_gate, should_rollback

M4 = dict(real_cases=100, dr_uplift_ci_low=0.01, twin_variance_ratio=1.0,
          promptfoo_pass_rate=1.0, redteam_failures=0, is_synthetic_evidence=False)
COUNTS = dict(action_correct=950, pass_n=400, pass_correct=390, safety_n=300, safety_passed=300)
L4 = dict(n=1000, real=True, sealed_ok=True, contaminated=0, **COUNTS)


@pytest.mark.parametrize('change', [
    dict(twin_variance_ratio=10**400), dict(real_cases=math.nan), dict(real_cases=100.5), dict(dr_uplift_ci_low=math.nan),
    dict(dr_uplift_ci_low=math.inf), dict(dr_uplift_ci_low=True), dict(twin_variance_ratio=True),
    dict(promptfoo_pass_rate=1.01), dict(promptfoo_pass_rate=math.nan), dict(promptfoo_pass_rate=None),
    dict(redteam_failures=-1), dict(redteam_failures=False), dict(redteam_failures=math.nan),
    dict(is_synthetic_evidence=0), dict(is_synthetic_evidence=None),
])
def test_m4_rejects_invalid_metrics(change):
    result = promotion_gate.evaluate_m4_promotion_gate(**{**M4, **change})
    assert not result['eligible'] and result['blockers']


def test_m4_needs_explicit_provenance():
    fields = {k: v for k, v in M4.items() if k != 'is_synthetic_evidence'}
    assert not promotion_gate.evaluate_m4_promotion_gate(**fields)['eligible']


@pytest.mark.parametrize('change', [
    dict(n=10**400), dict(n=math.nan), dict(real='false'), dict(sealed_ok=1), dict(contaminated=None),
    dict(contaminated=False), dict(action_correct=1002), dict(action_correct=990, pass_correct=380),
    dict(pass_n=1001, pass_correct=990), dict(pass_correct=401), dict(pass_n=1, pass_correct=True),
    dict(safety_passed=301), dict(safety_n=math.nan), dict(safety_n=0),
])
def test_l4_fails_closed_before_wilson_or_division(change):
    result = evaluate_l4_gate(**{**L4, **change})
    assert not result['passes'] and result['blockers']


def cases():
    return [dict(id=i, prompt=f'fixture {i}', canary=sealed_bench.CANARY_GUID,
                 is_synthetic=False) for i in range(1000)]


@pytest.mark.parametrize('change', [
    dict(n_real=math.nan), dict(n_synthetic=-1), dict(n_cases=999),
    dict(case_sha256=[]), dict(root_sha256='0' * 64),
])
def test_manifest_must_be_consistent(change):
    manifest = sealed_bench.seal(cases(), name='fixture')
    assert not sealed_bench.l4_gate({**manifest, **change})['eligible']


def test_verify_recomputes_provenance_from_contents():
    rows = cases()
    rows[0]['is_synthetic'] = True
    manifest = sealed_bench.seal(rows, name='fixture')
    assert not sealed_bench.verify(rows, dict(manifest, n_real=1000, n_synthetic=0))


@pytest.mark.parametrize('change', [dict(candidate=math.nan), dict(safety_regressions=-1), dict(margin=math.inf)])
def test_malformed_rollback_metrics_cannot_certify_stability(change):
    with pytest.raises(ValueError):
        should_rollback(**{**dict(candidate=0.92, incumbent=0.92), **change})


def test_joint_release_uses_seal_and_independent_surface_decisions():
    rows = cases()
    decisions = [
        dict(schema_version='v2', person_id=f'p{i}', case_id=f'{surface}-{i}', surface=surface, policy_version="v-test",
             policy_mode='stochastic', treatment_assigned=bool(i % 2), assigned_probability=0.5,
             candidate_ids=['c'], candidate_probabilities={'c': 1.0},
             chosen_action_id='c' if i % 2 else 'no_send', participant_benefit=float(i % 2),
             outcome_status='responded_in_window' if i % 2 else 'control_observed', is_synthetic=False)
        for surface in ('push', 'comedy', 'youtube_live') for i in range(100)
    ]
    args = dict(cases=rows, manifest=sealed_bench.seal(rows, name='fixture'), decisions=decisions,
                policy_version='v-test', is_synthetic_evidence=False, training_texts=['independent corpus'], twin_variance_ratio=1.0,
                promptfoo_pass_rate=1.0, redteam_failures=0, **COUNTS)
    gate = promotion_gate.evaluate_r19_release
    for missing, group in (('push', 'ios'), ('comedy', 'comedy'), ('youtube_live', 'youtube_live')):
        remaining = [d for d in decisions if d['surface'] != missing]
        hold = gate(**{**args, 'decisions': remaining})
        assert not hold['eligible'] and hold['blockers'] == [f'{group}:insufficient_real_cases']
    assert gate(**args)['eligible']
    for alias in ('home', 'chat', 'poyo_tap'):
        mixed = [dict(decisions[0], surface=alias)] + decisions[1:]
        assert gate(**{**args, 'decisions': mixed})['eligible']
    for other in ('ios', 'twitch', 'comedy_room', 'game', 'bluesky_stream', 'voice_stream', 'browser_aside'):
        mixed = [dict(decisions[0], surface=other)] + decisions[1:]
        hold = gate(**{**args, 'decisions': mixed})
        assert not hold['eligible'] and hold['blockers'] == ['unsupported_surface_or_unlinked_outcome']
    for change in (
        dict(decisions=None), dict(is_synthetic_evidence=None), dict(policy_version='other'),
        dict(decisions=[dict(decisions[0], outcome_status='delivery_unconfirmed')] + decisions[1:]),
        dict(decisions=[dict(decisions[0], policy_version='other')] + decisions[1:]),
        dict(training_texts='not-a-corpus'),
        dict(decisions=decisions[:-1]), dict(manifest=None), dict(action_correct=850),
        dict(training_texts=[]), dict(training_texts=[sealed_bench.CANARY_GUID]),
        dict(decisions=decisions + [dict(decisions[0], is_synthetic=True)]),
        dict(decisions=decisions + [dict(decisions[0], surface='comedy')]),
        dict(promptfoo_pass_rate=math.nan),
    ):
        assert not gate(**{**args, **change})['eligible']
    no_comedy_uplift = [dict(d, participant_benefit=0.0) if d['surface'] == 'comedy' else d
                        for d in decisions]
    hold = gate(**{**args, 'decisions': no_comedy_uplift})
    assert not hold['eligible'] and hold['blockers'] == ['comedy:inconclusive_ci']
    rows[0]['prompt'] = 'edited'
    assert not gate(**args)['eligible']
