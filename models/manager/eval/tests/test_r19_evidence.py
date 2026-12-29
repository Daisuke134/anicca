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


def fixture_cohorts(decisions):
    return {group: promotion_gate.r19_cohort_sha256(
        [d for d in decisions if promotion_gate._R19_GROUP[d['surface']] == group])
        for group in ('ios', 'comedy', 'youtube_live')}


def joint_inputs():
    rows = cases()
    decisions = [
        dict(schema_version='v2', person_id=f'p{i}', case_id=f'{surface}-{i}', surface=surface, policy_version="v-test",
             fallback=False, benefit_conflict=False, manager_verified=True,
             policy_mode='stochastic', treatment_assigned=bool(i % 2), assigned_probability=0.5,
             candidate_ids=['c'], candidate_probabilities={'c': 1.0},
             chosen_action_id='c' if i % 2 else 'no_send', participant_benefit=float(i % 2),
             outcome_status='responded_in_window' if i % 2 else 'control_observed', is_synthetic=False)
        for surface in ('push', 'comedy', 'youtube_live') for i in range(100)
    ]
    groups = ('ios', 'comedy', 'youtube_live')
    current = fixture_cohorts(decisions)
    return dict(load_current_cohorts=lambda version: current, cases=rows, manifest=sealed_bench.seal(rows, name='fixture'), decisions=decisions,
                policy_version='v-test', is_synthetic_evidence=False, training_texts=['independent corpus'],
                twin_variance_ratio=1.0, promptfoo_pass_rate=1.0, redteam_failures=0, **COUNTS,
                preregistered_harm_limits=dict.fromkeys(groups, 0.02),
                harm_results={group: dict(cohort_sha256=current[group], policy_version='v-test', is_synthetic=False,
                                          n_treated=50, n_control=50, ci95_high=0.02)
                              for group in groups})


def test_joint_release_requires_real_harm_results_even_with_positive_benefit():
    args = joint_inputs()
    del args['harm_results'], args['preregistered_harm_limits']
    hold = promotion_gate.evaluate_r19_release(**args)
    assert not hold['eligible']
    assert hold['blockers'] == [f'{group}:invalid_harm_evidence'
                                for group in ('ios', 'comedy', 'youtube_live')]


@pytest.mark.parametrize('change', [
    dict(ci95_high=None), dict(ci95_high=math.nan), dict(ci95_high=True), dict(ci95_high=-1.01),
    dict(n_control=49), dict(n_treated=50.0), dict(is_synthetic=True), dict(policy_version='other'),
])
def test_joint_release_rejects_unusable_or_mismatched_harm_evidence(change):
    args = joint_inputs()
    args['harm_results']['comedy'].update(change)
    hold = promotion_gate.evaluate_r19_release(**args)
    assert not hold['eligible'] and hold['blockers'] == ['comedy:invalid_harm_evidence']


def test_joint_release_checks_each_preregistered_margin_without_pooling():
    args = joint_inputs()
    del args['preregistered_harm_limits']['ios']
    args['preregistered_harm_limits']['comedy'] = True
    args['harm_results']['youtube_live']['ci95_high'] = 0.02001
    hold = promotion_gate.evaluate_r19_release(**args)
    assert not hold['eligible']
    assert hold['blockers'] == ['ios:invalid_harm_evidence', 'comedy:invalid_harm_evidence',
                                'youtube_live:harm_upper_bound_exceeds_limit']


def test_joint_release_uses_seal_and_independent_surface_decisions():
    args = joint_inputs()
    rows, decisions = args['cases'], args['decisions']
    gate = promotion_gate.evaluate_r19_release
    for missing, group in (('push', 'ios'), ('comedy', 'comedy'), ('youtube_live', 'youtube_live')):
        remaining = [d for d in decisions if d['surface'] != missing]
        hold = gate(**{**args, 'decisions': remaining})
        assert not hold['eligible'] and hold['blockers'] == [f'{group}:insufficient_real_cases']
    assert gate(**args)['eligible']
    for alias in ('home', 'chat', 'poyo_tap'):
        mixed = [dict(decisions[0], surface=alias)] + decisions[1:]
        updated = fixture_cohorts(mixed)
        harm = {**args['harm_results'], 'ios': dict(args['harm_results']['ios'], cohort_sha256=updated['ios'])}
        assert gate(**{**args, 'decisions': mixed, 'harm_results': harm,
                       'load_current_cohorts': lambda version: updated})['eligible']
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


def test_current_cohort_required_even_with_complete_outcomes():
    args = joint_inputs()
    args.pop('load_current_cohorts', None)
    assert not promotion_gate.evaluate_r19_release(**args)['eligible']


def test_benefit_without_control_engagement_is_still_an_observation():
    args = joint_inputs()
    control = args['decisions'][0]
    control.update(outcome_status='control_unobserved', proximal_engagement=None)
    assert promotion_gate.evaluate_r19_release(**args)['eligible']
    control.update(participant_benefit=None)
    assert not promotion_gate.evaluate_r19_release(**args)['eligible']


def test_equal_size_harm_cohorts_are_not_interchangeable():
    args = joint_inputs()
    args['harm_results']['ios'] = args['harm_results']['comedy']
    assert not promotion_gate.evaluate_r19_release(**args)['eligible']


@pytest.mark.parametrize('change', [dict(fallback=True), dict(manager_verified=False), dict(benefit_conflict=True)])
def test_ineligible_export_assignments_are_not_scored(change):
    args = joint_inputs()
    args['decisions'][0].update(change)
    assert not promotion_gate.evaluate_r19_release(**args)['eligible']


def test_withdrawn_person_removed_across_all_groups_before_dr(monkeypatch):
    args = joint_inputs()
    current = args['load_current_cohorts']('v-test')
    assert promotion_gate.evaluate_r19_release(**args)['eligible']
    current.update(fixture_cohorts([d for d in args['decisions'] if d['person_id'] != 'p0']))
    monkeypatch.setattr(promotion_gate, 'evaluate_policy_promotion', lambda rows: pytest.fail('stale batch'))
    result = promotion_gate.evaluate_r19_release(**args)
    assert not result['eligible'] and result['blockers'] == [
        f'{group}:current_cohort_mismatch' for group in ('ios', 'comedy', 'youtube_live')]


def test_replaced_assignment_or_unavailable_registry_holds_release():
    args = joint_inputs()
    args['decisions'][0]['case_id'] = 'replacement'
    assert not promotion_gate.evaluate_r19_release(**args)['eligible']

    def unavailable(version):
        assert version == 'v-test'
        raise OSError('private data')

    result = promotion_gate.evaluate_r19_release(**dict(args, load_current_cohorts=unavailable))
    assert not result['eligible'] and result['blockers'] == ['current_cohorts_unavailable']


def test_candidates_are_bound_even_when_chosen_action_and_policy_are_unchanged():
    args = joint_inputs()
    row = args['decisions'][1]
    row.update(candidate_ids=['c', 'other'], candidate_probabilities={'c': 0.2, 'other': 0.8})
    assert not promotion_gate.evaluate_r19_release(**args)['eligible']
    digest = promotion_gate.r19_cohort_sha256([row])
    row.update(candidate_probabilities={'other': 0.8, 'c': 0.2})
    assert promotion_gate.r19_cohort_sha256([row]) == digest
    row.update(candidate_probabilities={'other': 0.6, 'c': 0.4})
    assert promotion_gate.r19_cohort_sha256([row]) != digest


@pytest.mark.parametrize('field', ['fallback', 'benefit_conflict', 'manager_verified'])
def test_stripping_ios_evidence_flags_does_not_bypass_validation(field):
    args = joint_inputs()
    args['decisions'][0].pop(field, None)
    assert not promotion_gate.evaluate_r19_release(**args)['eligible']


def test_final_l4_receiver_gets_only_the_unrounded_release_aggregate_once():
    import json
    from models.manager.release.release_gate import _l4_ok

    received = []
    result = promotion_gate.evaluate_r19_release(**joint_inputs(), receive_l4_result=received.append)
    assert result == {'eligible': True, 'blockers': []}
    assert received == [evaluate_l4_gate(**L4)]
    assert set(received[0]) == {'passes', 'blockers', 'metrics'}
    assert set(received[0]['metrics']) == {
        'n', 'action_accuracy', 'action_ci_low', 'pass_restraint', 'safety_pass_rate'}
    assert _l4_ok(json.loads(json.dumps(received[0], allow_nan=False)))


def test_failed_joint_evaluation_never_delivers_the_l4_aggregate():
    args = joint_inputs()
    received = []
    for change in (dict(manifest=None), dict(load_current_cohorts=None), dict(harm_results=None),
                   dict(redteam_failures=1)):
        result = promotion_gate.evaluate_r19_release(**dict(args, **change), receive_l4_result=received.append)
        assert not result['eligible'] and not received
    assert not promotion_gate.evaluate_r19_release(**args, receive_l4_result=True)['eligible']
