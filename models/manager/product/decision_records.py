"""Durable, replay-safe JSONL ingest. All writers lock the same journal."""
import fcntl
import json
import math
import os
import re
from pathlib import Path

_LEGACY_EVENTS = {
    'notification_delivered', 'notification_opened', 'app_opened',
    'responded', 'skipped', 'saved', 'shared', 'shown', 'thumbs_up', 'thumbs_down',
}
_V2_EVENTS = _LEGACY_EVENTS | {
    'completed_step', 'dismissed', 'benefit_check', 'consent_revoked',
}
_V2_SURFACES = {'home', 'push', 'chat', 'poyo_tap'}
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


def _validate_v2_record(record):
    _check_no_pii(record)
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


def ingest(path, owner, body):
    record_id, record = body['record_id'], dict(body['record'])
    if not isinstance(record_id, str) or len(record_id) != 64:
        raise ValueError('invalid record id')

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
            if existing['person_id'] == owner and existing['record_id'] == record_id:
                if existing != row:
                    raise ValueError('conflicting replay')
                return {'accepted': True, 'record_id': record_id}
        journal.write(json.dumps(row, sort_keys=True, allow_nan=False) + '\n')
        journal.flush()
        os.fsync(journal.fileno())
    return {'accepted': True, 'record_id': record_id}


_OUTCOME_EVENTS = {
    'benefit_check', 'thumbs_up', 'thumbs_down',
    'responded', 'completed_step', 'dismissed', 'skipped',
}


def summarize(path):
    """Aggregate real, consented suffering-reduction outcomes.

    Strictly excludes synthetic records (is_synthetic=True), legacy non-v2
    records without explicit synthetic/consent flags, and any subject who
    logged a consent_revoked event.
    """
    journal_path = Path(path)
    empty = {
        'real_decisions_total': 0,
        'real_outcomes_measured': 0,
        'real_suffering_reduced_count': 0,
        'real_suffering_reduced_rate': None,
        'real_unique_people_measured': 0,
        'real_unique_people_reduced': 0,
        'synthetic_excluded_count': 0,
        'revoked_excluded_count': 0,
    }
    if not journal_path.exists():
        return empty

    rows = []
    with journal_path.open('r', encoding='utf-8') as journal:
        fcntl.flock(journal, fcntl.LOCK_SH)
        for line in journal:
            line = line.strip()
            if not line:
                continue
            rows.append(json.loads(line))

    revoked_subjects = {
        r.get('person_id')
        for r in rows
        if r.get('event') == 'consent_revoked' and r.get('person_id')
    }

    # First pass: index real consented treatment decisions by (person_id, delivery_id)
    real_deliveries = set()
    real_decisions_total = 0
    synthetic_excluded_count = 0
    revoked_excluded_count = 0

    for r in rows:
        owner = r.get('person_id')
        if owner in revoked_subjects:
            revoked_excluded_count += 1
            continue
        if 'event' in r:
            continue
        if r.get('schema_version') != 'v2' or r.get('is_synthetic') is not False:
            synthetic_excluded_count += 1
            continue
        consent = r.get('consent') or {}
        if not consent.get('research_data', False):
            continue
        if r.get('treatment_assigned') is True:
            real_decisions_total += 1
            did = r.get('delivery_id')
            if did:
                real_deliveries.add((owner, did))

    # Second pass: count real consented outcomes
    real_outcomes_measured = 0
    real_suffering_reduced_count = 0
    people_measured = set()
    people_reduced = set()

    for r in rows:
        owner = r.get('person_id')
        if owner in revoked_subjects:
            continue
        event = r.get('event')
        if event not in _OUTCOME_EVENTS:
            continue
        if r.get('schema_version') != 'v2' or r.get('is_synthetic') is True:
            synthetic_excluded_count += 1
            continue
        did = r.get('delivery_id')
        linked_real = (owner, did) in real_deliveries if did else False
        explicit_real = r.get('is_synthetic') is False
        if not (linked_real or explicit_real):
            synthetic_excluded_count += 1
            continue

        real_outcomes_measured += 1
        if owner:
            people_measured.add(owner)

        benefit = r.get('benefit_score')
        reduced = (
            event == 'thumbs_up'
            or (event == 'benefit_check' and _is_finite_number(benefit) and float(benefit) >= 0.6)
        )
        if reduced:
            real_suffering_reduced_count += 1
            if owner:
                people_reduced.add(owner)

    rate = (
        round(real_suffering_reduced_count / real_outcomes_measured, 4)
        if real_outcomes_measured > 0
        else None
    )
    return {
        'real_decisions_total': real_decisions_total,
        'real_outcomes_measured': real_outcomes_measured,
        'real_suffering_reduced_count': real_suffering_reduced_count,
        'real_suffering_reduced_rate': rate,
        'real_unique_people_measured': len(people_measured),
        'real_unique_people_reduced': len(people_reduced),
        'synthetic_excluded_count': synthetic_excluded_count,
        'revoked_excluded_count': revoked_excluded_count,
    }
