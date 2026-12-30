"""Durable, replay-safe JSONL ingest. All writers lock the same journal."""
import fcntl
import json
import math
import os
import re
from pathlib import Path

from models.manager.ontology.taxonomy import SURFACES as _TAXONOMY_SURFACES

_LEGACY_EVENTS = {
    'notification_delivered', 'notification_opened', 'app_opened',
    'responded', 'skipped', 'saved', 'shared', 'shown', 'thumbs_up', 'thumbs_down',
}
_V2_EVENTS = _LEGACY_EVENTS | {
    'completed_step', 'dismissed', 'benefit_check', 'consent_revoked',
}
_V2_SURFACES = set(_TAXONOMY_SURFACES) | {'bluesky_stream', 'youtube_live', 'voice_stream', 'browser_aside'}
_V2_POLICY_MODES = {'stochastic', 'deterministic'}
_FORBIDDEN_PII_KEYS = {
    'message_text', 'text', 'raw_text', 'body', 'content', 'prompt', 'response_text',
    'name', 'full_name', 'first_name', 'last_name', 'email', 'phone', 'phone_number',
    'address', 'birth_date', 'dob', 'ssn',
}
_EMAIL_RE = re.compile(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}')
_PHONE_RE = re.compile(
    r'(?<!\d)(?:\+\d{1,3}[\s.-]?\d{1,4}[\s.-]?\d{3,4}[\s.-]?\d{3,4}|\(?\d{2,4}\)?[\s.-]\d{3,4}[\s.-]\d{4})(?!\d)'
)


def _is_finite_number(value):
    return not isinstance(value, bool) and isinstance(value, (int, float)) and math.isfinite(value)


def _check_no_pii(obj):
    if isinstance(obj, dict):
        for key, value in obj.items():
            if isinstance(key, str) and key.lower() in _FORBIDDEN_PII_KEYS:
                raise ValueError(f'forbidden pii key: {key}')
            _check_no_pii(value)
    elif isinstance(obj, list):
        for item in obj:
            _check_no_pii(item)
    elif isinstance(obj, str):
        if _EMAIL_RE.search(obj) or _PHONE_RE.search(obj):
            raise ValueError('pii detected in record value')


_IOS_CASE = re.compile(
    r'(?:chat-|anicca-d[me])[a-f0-9]{8}-[a-f0-9]{4}-4[a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}',
    re.I | re.ASCII,
)


def _validate_v2_record(record):
    # Valid V13 UUIDs can contain digit-only groups resembling a phone number.
    _check_no_pii({k: v for k, v in record.items() if not (
        k in ('case_id', 'delivery_id') and isinstance(v, str) and _IOS_CASE.fullmatch(v)
    )})
    case_id = record.get('case_id')
    if not isinstance(case_id, str) or not case_id:
        raise ValueError('missing case_id')

    if 'event' in record:
        if record.get('event') not in _V2_EVENTS:
            raise ValueError('invalid event')
        if not _is_finite_number(record.get('observed_at')):
            raise ValueError('invalid observed_at')
        delivery_id = record.get('delivery_id')
        if delivery_id is not None and (not isinstance(delivery_id, str) or not delivery_id):
            raise ValueError('invalid delivery_id')
        if record['event'] == 'benefit_check' and type(record.get('is_synthetic')) is not bool:
            raise ValueError('benefit_check requires boolean is_synthetic')
        if 'benefit_score' in record and record['benefit_score'] is not None:
            score = record['benefit_score']
            if not _is_finite_number(score) or not 0.0 <= score <= 1.0:
                raise ValueError('invalid benefit_score')
        return

    # v2 Decision record
    if record.get('surface') not in _V2_SURFACES:
        raise ValueError('invalid surface')
    if not _is_finite_number(record.get('decision_point_at')):
        raise ValueError('invalid decision_point_at')
    if not isinstance(record.get('available'), bool):
        raise ValueError('invalid available')

    consent = record.get('consent')
    if not isinstance(consent, dict):
        raise ValueError('missing consent')
    if (
        not isinstance(consent.get('simulation'), bool)
        or not isinstance(consent.get('research_data'), bool)
        or not isinstance(consent.get('consent_version'), str)
        or not consent['consent_version']
    ):
        raise ValueError('invalid consent')

    personal_history = record.get('personal_history')
    if not isinstance(personal_history, dict):
        raise ValueError('missing personal_history')
    persona_version = personal_history.get('persona_version')
    history_hash = personal_history.get('history_hash')
    prior_turns_count = personal_history.get('prior_turns_count')
    if (
        (persona_version is not None and not isinstance(persona_version, str))
        or not isinstance(history_hash, str)
        or not history_hash
        or isinstance(prior_turns_count, bool)
        or not isinstance(prior_turns_count, int)
        or prior_turns_count < 0
    ):
        raise ValueError('invalid personal_history')

    treatment_assigned = record.get('treatment_assigned')
    if not isinstance(treatment_assigned, bool):
        raise ValueError('invalid treatment_assigned')

    delivery_id = record.get('delivery_id')
    if treatment_assigned:
        if not isinstance(delivery_id, str) or not delivery_id:
            raise ValueError('missing delivery_id for treatment')
    elif delivery_id is not None and (not isinstance(delivery_id, str) or not delivery_id):
        raise ValueError('invalid delivery_id')

    policy_mode = record.get('policy_mode')
    if policy_mode not in _V2_POLICY_MODES:
        raise ValueError('invalid policy_mode')

    probability = record.get('assigned_probability')
    if not _is_finite_number(probability) or not 0 < probability <= 1:
        raise ValueError('invalid assignment probability')
    if policy_mode == 'deterministic' and not math.isclose(probability, 1.0, abs_tol=1e-9):
        raise ValueError('deterministic policy requires assigned_probability == 1.0')

    candidate_ids = record.get('candidate_ids')
    if (
        not isinstance(candidate_ids, list)
        or not candidate_ids
        or not all(isinstance(cid, str) and cid for cid in candidate_ids)
        or len(set(candidate_ids)) != len(candidate_ids)
    ):
        raise ValueError('invalid candidate_ids')

    candidate_probs = record.get('candidate_probabilities')
    if not isinstance(candidate_probs, dict) or set(candidate_probs.keys()) != set(candidate_ids):
        raise ValueError('candidate_probabilities must match candidate_ids')
    prob_sum = 0.0
    for val in candidate_probs.values():
        if not _is_finite_number(val) or not 0.0 <= val <= 1.0:
            raise ValueError('invalid candidate probability')
        prob_sum += float(val)
    if not math.isclose(prob_sum, 1.0, abs_tol=1e-6):
        raise ValueError('candidate_probabilities must sum to 1.0')

    chosen_action_id = record.get('chosen_action_id')
    if treatment_assigned:
        if chosen_action_id not in candidate_ids:
            raise ValueError('chosen_action_id must be in candidate_ids')
    else:
        if chosen_action_id != 'no_send':
            raise ValueError('no-send decision must have chosen_action_id == no_send')

    for key in ('intervention_type', 'policy_version', 'backend'):
        if not isinstance(record.get(key), str) or not record[key]:
            raise ValueError(f'missing {key}')
    if not isinstance(record.get('fallback'), bool):
        raise ValueError('invalid fallback')
    if not isinstance(record.get('is_synthetic'), bool):
        raise ValueError('invalid is_synthetic')

    sim_predictions = record.get('sim_predictions')
    if sim_predictions is not None:
        if not isinstance(sim_predictions, dict):
            raise ValueError('invalid sim_predictions')
        for k, v in sim_predictions.items():
            if not isinstance(k, str) or not k or not _is_finite_number(v) or not 0.0 <= v <= 1.0:
                raise ValueError('invalid sim_predictions entry')


def _require_fresh(existing, owner, case):
    if (existing['person_id'] == owner and (existing.get('event') == 'consent_revoked'
                                           or existing.get('case_id') == case)):
        raise ValueError('revoked or previously observed case')


def ingest(path, owner, body, *, before_assignment=None):
    record_id, record = body['record_id'], dict(body['record'])
    if not isinstance(record_id, str) or len(record_id) != 64:
        raise ValueError('invalid record id')

    if before_assignment is None and ('forecast_mac' in record or 'prediction_mac' in record):
        raise ValueError('reserved research receipt')
    if record.get('schema_version') == 'v2':
        _validate_v2_record(record)
    else:
        if not isinstance(record.get('delivery_id'), str) or not record['delivery_id']:
            raise ValueError('missing delivery id')
        if 'stimulus' in record:
            stimulus = record['stimulus']
            probability = stimulus['assigned_probability']
            if isinstance(probability, bool) or not isinstance(probability, (int, float)) or not math.isfinite(probability) or not 0 < probability <= 1:
                raise ValueError('invalid assignment probability')
            for key in ('message_id', 'policy_version'):
                if not isinstance(stimulus.get(key), str):
                    raise ValueError('missing assignment metadata')
            if not isinstance(record.get('fallback'), bool) or not isinstance(record.get('backend'), str):
                raise ValueError('missing provenance')
            if record['backend'] != 'manager-v1':
                record['fallback'] = True
        elif record.get('event') not in _LEGACY_EVENTS:
            raise ValueError('invalid event')

    record['person_id'] = owner
    row = dict(record, record_id=record_id)
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('a+', encoding='utf-8') as journal:
        fcntl.flock(journal, fcntl.LOCK_EX)
        journal.seek(0)
        for line in journal:
            existing = json.loads(line)
            if before_assignment is not None:
                _require_fresh(existing, owner, record['case_id'])
            if existing['person_id'] == owner and existing['record_id'] == record_id:
                if existing != row:
                    raise ValueError('conflicting replay')
                return {'accepted': True, 'record_id': record_id}
            # A new transport ID cannot replace an assignment after observing its outcome.
            if (record.get('schema_version') == existing.get('schema_version') == 'v2'
                    and 'event' not in record and 'event' not in existing
                    and existing['person_id'] == owner and existing.get('case_id') == record['case_id']):
                if {k: v for k, v in existing.items() if k != 'record_id'} != record:
                    raise ValueError('conflicting case assignment')
                return {'accepted': True, 'record_id': record_id}
        if before_assignment is not None:
            from .export_cases import _check_account_deletions
            _check_account_deletions(path, {owner})
            if before_assignment() is not True:
                raise ValueError('inactive enrollment')
        journal.write(json.dumps(row, sort_keys=True, allow_nan=False) + '\n')
        journal.flush()
        os.fsync(journal.fileno())
    return {'accepted': True, 'record_id': record_id}


def summarize(path):
    """One linked in-window participant rating per treated case.

    Preserve historical real_* totals by assignment, including failed sends.
    Report confirmed exposure separately. Neither measures causal relief.
    """
    from .export_cases import export_journal_cases
    result = export_journal_cases(path)
    treated = [c for c in result['cases'] if c['treatment_assigned']]
    rated = [c for c in treated if c['participant_benefit'] is not None]
    positive = [c for c in rated if c['participant_benefit'] >= 0.6]
    after_delivery = [c['post_exposure_benefit'] for c in treated if c['post_exposure_benefit'] is not None]
    return {
        'measurement_basis': 'send_assignment',
        'delivery_confirmed': sum(c['delivery_confirmed'] for c in treated),
        'post_exposure_benefit_observed': len(after_delivery),
        'post_exposure_benefit_at_least_0_6': sum(score >= 0.6 for score in after_delivery),
        'real_decisions_total': len(treated),
        'real_outcomes_measured': len(rated),
        'real_suffering_reduced_count': len(positive),
        'real_suffering_reduced_rate': round(len(positive)/len(rated), 4) if rated else None,
        'real_unique_people_measured': len({c['person_id'] for c in rated}),
        'real_unique_people_reduced': len({c['person_id'] for c in positive}),
        'synthetic_excluded_count': result['counts']['synthetic_rows_excluded'],
        'revoked_excluded_count': result['counts']['revoked_rows_excluded'],
        'measure': 'participant_benefit_at_least_0.6',
    }


def audit_id_binding_join_rate(
    path,
    *,
    window_seconds: float = 86400.0,
    min_delivery_binding_rate: float = 0.0,
    max_orphan_event_rate: float = 0.05,
):
    """Audit 1-to-1 (person_id, case_id) binding across decision -> delivery -> open -> action/benefit.

    Strictly separates `treatment_assigned=True` vs `no_send` control (`treatment_assigned=False`),
    excludes synthetic and non-consenting cases, honors person-wide revocation, and flags orphan outcome
    events that fail to join any recorded decision (e.g. broken push/social ID plumbing).
    """
    journal_path = Path(path)
    if not journal_path.exists():
        raise FileNotFoundError(f'decision journal not found: {journal_path}')

    decisions = {}
    events = []
    revoked_people = set()
    synthetic_keys = set()
    synthetic_excluded = 0

    for raw_line in journal_path.read_text(encoding='utf-8').splitlines():
        line = raw_line.strip()
        if not line:
            continue
        row = json.loads(line)
        if row.get('schema_version') != 'v2':
            continue
        person_id = row.get('person_id')
        case_id = row.get('case_id')
        if not isinstance(person_id, str) or not isinstance(case_id, str):
            continue
        key = (person_id, case_id)

        if 'event' in row:
            if row['event'] == 'consent_revoked':
                revoked_people.add(person_id)
                continue
            if row.get('is_synthetic', False) is not False:
                synthetic_excluded += 1
                continue
            events.append((key, row))
        else:
            if row.get('is_synthetic') is not False:
                synthetic_keys.add(key)
                synthetic_excluded += 1
                continue
            decisions[key] = row

    revoked_excluded = 0
    no_consent_keys = set()
    for key, decision in list(decisions.items()):
        consent = decision.get('consent')
        if key[0] in revoked_people:
            del decisions[key]
            revoked_excluded += 1
        elif not isinstance(consent, dict) or consent.get('research_data') is not True:
            del decisions[key]
            no_consent_keys.add(key)

    treated_keys = {k for k, d in decisions.items() if d.get('treatment_assigned') is True}
    no_send_keys = {k for k, d in decisions.items() if d.get('treatment_assigned') is False}

    delivered_keys = set()
    opened_keys = set()
    action_or_relief_keys = set()
    orphan_events = 0
    in_window_events = 0
    out_of_window_events = 0

    for key, ev in events:
        if key[0] in revoked_people:
            revoked_excluded += 1
            continue
        if key in no_consent_keys or key in synthetic_keys:
            continue
        decision = decisions.get(key)
        if decision is None:
            orphan_events += 1
            continue
        dt = float(ev['observed_at']) - float(decision['decision_point_at'])
        if dt < 0 or dt > window_seconds:
            out_of_window_events += 1
            continue
        in_window_events += 1
        ev_type = ev['event']
        if (decision.get('surface'), ev_type) in (
            ('chat', 'shown'), ('push', 'notification_delivered'),
        ):
            if ev.get('delivery_id') is None or ev['delivery_id'] == decision.get('delivery_id'):
                delivered_keys.add(key)
        elif ev_type in ('notification_opened', 'app_opened'):
            opened_keys.add(key)
        elif ev_type == 'completed_step':
            action_or_relief_keys.add(key)
        elif ev_type == 'benefit_check':
            score = ev.get('benefit_score')
            if isinstance(score, (int, float)) and not isinstance(score, bool) and float(score) >= 0.6:
                action_or_relief_keys.add(key)

    total_events_checked = in_window_events + out_of_window_events + orphan_events
    orphan_rate = (orphan_events / total_events_checked) if total_events_checked > 0 else 0.0
    treated_count = len(treated_keys)
    treated_delivered = len(treated_keys & delivered_keys)
    delivery_binding_rate = (treated_delivered / treated_count) if treated_count > 0 else 0.0

    passed = (
        orphan_rate <= max_orphan_event_rate
        and (treated_count == 0 or delivery_binding_rate >= min_delivery_binding_rate)
    )
    return {
        'passed': passed,
        'window_seconds': window_seconds,
        'treated_decisions': treated_count,
        'no_send_control_decisions': len(no_send_keys),
        'delivered_count': treated_delivered,
        'opened_count': len(treated_keys & opened_keys),
        'action_or_relief_count': len(treated_keys & action_or_relief_keys),
        'no_send_action_or_relief_count': len(no_send_keys & action_or_relief_keys),
        'delivery_binding_rate': round(delivery_binding_rate, 6),
        'orphan_events': orphan_events,
        'orphan_event_rate': round(orphan_rate, 6),
        'out_of_window_events': out_of_window_events,
        'synthetic_excluded': synthetic_excluded,
        'revoked_excluded': revoked_excluded,
        'excluded_no_consent': len(no_consent_keys),
    }
