"""Read-only ManagerBench JSONL projection of the committed private journal.

Usage: python -m models.manager.product.export_cases /private/cases.db > /private/cases.jsonl
Never writes to the source DB or invents negative outcomes for missing callbacks.
"""
import fcntl
import hashlib
import json
import math
import os
import sqlite3
import stat
import sys
import time
from contextlib import ExitStack, contextmanager
from datetime import datetime, timezone
from pathlib import Path


WINDOW_SEC = 1800
ENGAGED = {'notification_opened', 'app_opened', 'saved', 'shared'}
POSITIVE_EVENTS = {'responded', 'completed_step', 'thumbs_up'}
NEGATIVE_EVENTS = {'skipped', 'dismissed', 'thumbs_down'}
DELIVERY_EVENTS = {'notification_delivered', 'shown'}


def reaction_label(decision, now):
    """Reaction label rule v0.1 (anicca-ops #1385). Returns (label, label_basis).

    None means the row is not used for learning (window still open, or delivery unconfirmed).
    """
    observations = decision['observations']
    in_window = {o['event'] for o in observations if o['in_window']}
    delivered = any(o['event'] == 'notification_delivered' for o in observations)
    if 'responded' in in_window:
        return 1.0, 'responded_in_window'
    if in_window & ENGAGED:
        return 0.5, 'engaged_in_window'
    if 'skipped' in in_window and delivered:
        return 0.0, 'skipped_after_delivery'
    if delivered:
        if now >= decision['decision_point_at'] + WINDOW_SEC:
            return 0.0, 'no_reaction_after_delivery'
        return None, 'window_open'
    return None, 'delivery_unconfirmed'


def export_cases(path, now=None):
    now = time.time() if now is None else now
    with sqlite3.connect(Path(path).resolve().as_uri() + '?mode=ro', uri=True) as db:
        for (body,) in db.execute('SELECT body FROM cases ORDER BY subject,id'):
            decision = json.loads(body)
            row = decision.get('managerbench_case')
            if row is None:
                continue  # Legacy rows lack the new conditioning/provenance contract.
            for observation in decision['observations']:
                if observation['in_window']:
                    event = observation['event']
                    row['response'][event] = True
                    stamp = datetime.fromtimestamp(observation['observed_at'], timezone.utc).isoformat(timespec='seconds')
                    key = event + '_at'
                    row['response'][key] = min(row['response'].get(key, stamp), stamp)
            row['label'], row['label_basis'] = reaction_label(decision, now)
            yield row


def _v2_outcome(decision, events, now, window_sec):
    decision_at = decision['decision_point_at']
    in_window = [
        e for e in events
        if decision_at <= e['observed_at'] <= min(now, decision_at + window_sec)
    ]

    benefit_events = [
        e for e in in_window
        if e['event'] == 'benefit_check'
        and type(e.get('benefit_score')) in (int, float)
        and 0 <= e['benefit_score'] <= 1 and math.isfinite(e['benefit_score'])
    ]
    participant_benefit = None
    if benefit_events:
        latest_benefit = max(benefit_events, key=lambda e: e['observed_at'])
        participant_benefit = float(latest_benefit['benefit_score'])

    if not decision['treatment_assigned']:
        if now < decision_at + window_sec:
            return None, 'window_open', participant_benefit
        in_window_names = {e['event'] for e in in_window}
        if in_window_names & POSITIVE_EVENTS:
            return 1.0, 'control_observed', participant_benefit
        if in_window_names & ENGAGED:
            return 0.5, 'control_observed', participant_benefit
        return 0.0, 'control_observed', participant_benefit

    # The journal is in callback arrival order, not necessarily event order.
    # Equal timestamps are possible when the client records whole seconds.
    delivered_at = min(
        (e['observed_at'] for e in in_window if e['event'] in DELIVERY_EVENTS),
        default=None,
    )
    if delivered_at is None:
        return None, 'delivery_unconfirmed', participant_benefit
    if now < decision_at + window_sec:
        return None, 'window_open', participant_benefit

    reactions = {e['event'] for e in in_window if e['observed_at'] >= delivered_at}
    if reactions & POSITIVE_EVENTS:
        return 1.0, 'responded_in_window', participant_benefit
    if reactions & ENGAGED:
        return 0.5, 'engaged_in_window', participant_benefit
    if reactions & NEGATIVE_EVENTS:
        return 0.0, 'skipped_after_delivery', participant_benefit
    return 0.0, 'no_reaction_after_delivery', participant_benefit


def _unique_fields(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError('duplicate journal field')
    return obj


def _present(path):
    # A dangling symlink must not be mistaken for an absent signal.
    try:
        path.lstat()
    except FileNotFoundError:
        return False
    return True


def _shared_reader(path):
    def safe_open(name, flags):
        fd = os.open(name, flags | os.O_NOFOLLOW | os.O_NONBLOCK)
        try:
            info = os.fstat(fd)
            if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
                raise OSError('unsafe journal path')
            fcntl.flock(fd, fcntl.LOCK_SH | fcntl.LOCK_NB)
        except BaseException:
            os.close(fd)
            raise
        return fd

    return open(path, 'r', encoding='utf-8', opener=safe_open)


@contextmanager
def _journal_snapshot(path):
    # The service atomically replaces the journal under a stable sibling
    # lock. Legacy writers lock the journal itself. Never create either.
    sibling = Path(str(path) + '.lock')
    pending = Path(str(path) + '.repair-pending')
    with ExitStack() as stack:
        lock = stack.enter_context(_shared_reader(sibling)) if _present(sibling) else None
        if _present(pending):
            raise OSError('journal repair pending')
        journal = stack.enter_context(_shared_reader(path))
        yield journal
        for name, stream in ((path, journal), (sibling, lock)):
            if stream is None:
                if _present(name):
                    raise OSError('journal lock appeared')
            else:
                info = name.lstat()
                if info.st_nlink != 1 or not os.path.samestat(info, os.fstat(stream.fileno())):
                    raise OSError('journal changed')
        if _present(pending):
            raise OSError('journal repair pending')


def export_journal_cases(path, now=None, include_synthetic=False, window_sec=WINDOW_SEC,
                         *, require_decisions=False):
    """Read-only v2 ManagerBench exporter from the JSONL decision/event journal.

    Enforces consent gating, availability filtering, synthetic separation,
    no-send control preservation, and proximal engagement vs. participant benefit separation.
    """
    now = time.time() if now is None else now
    counts = {
        'real_cases': 0,
        'synthetic_cases': 0,
        'excluded_synthetic': 0,
        'excluded_no_consent': 0,
        'excluded_unavailable': 0,
        'mismatched_delivery_events': 0,
        'conflicting_decisions': 0,
        'synthetic_rows_excluded': 0,
        'revoked_rows_excluded': 0,
        'unverified_events': 0,
    }
    journal_path = Path(path)
    if not require_decisions and not journal_path.exists():
        return {'cases': [], 'counts': counts}

    decisions = {}
    events_by_key = {}
    conflicts = set()
    rows_by_person = {}
    synthetic_by_person = {}
    with _journal_snapshot(journal_path) as journal:
        for line in journal:
            if not line.endswith('\n'):
                raise ValueError('incomplete journal record')
            try:
                row = json.loads(line, object_pairs_hook=_unique_fields)
            except RecursionError as error:
                raise ValueError('invalid journal record') from error
            if row.get('schema_version') != 'v2':
                continue
            person = row['person_id']
            if not isinstance(person, str) or not person or person.strip() != person:
                raise ValueError('invalid journal subject')
            if require_decisions:
                # Reuse the API contract on the original payload. The writer
                # adds its own subject and transport id after validation.
                from .decision_records import _validate_v2_record
                _validate_v2_record({k: v for k, v in row.items() if k not in ('person_id', 'record_id')})
            if person not in rows_by_person:
                # Older interrupted erasures can lack a repair signal.
                digest = hashlib.sha256(b'decision-erasure\0' + person.encode()).hexdigest()
                if _present(Path(str(journal_path) + '.erased-' + digest)):
                    raise OSError('erased journal subject still present')
            rows_by_person[person] = rows_by_person.get(person, 0) + 1
            if row.get('is_synthetic') is True:
                synthetic_by_person[person] = synthetic_by_person.get(person, 0) + 1
            key = (person, row['case_id'])
            if 'event' in row:
                events_by_key.setdefault(key, []).append(row)
            elif 'treatment_assigned' in row:
                row.pop('record_id', None)
                if decisions.setdefault(key, row) != row:
                    conflicts.add(key)

    if require_decisions and not decisions:
        raise ValueError('no v2 decision evidence')

    # Consent withdrawal applies to the person, not just the case it was sent
    # with (R-10: opt-out excluded from every count).
    revoked_people = {
        person for (person, _case), evs in events_by_key.items()
        if any(e.get('event') == 'consent_revoked' for e in evs)
    }

    counts['revoked_rows_excluded'] = sum(rows_by_person[p] for p in revoked_people)
    if not include_synthetic:
        counts['synthetic_rows_excluded'] = sum(
            n for person, n in synthetic_by_person.items() if person not in revoked_people)
    cases = []
    ordered_keys = sorted(
        decisions.keys(),
        key=lambda k: (decisions[k]['decision_point_at'], k[0], k[1]),
    )
    for key in ordered_keys:
        decision = decisions[key]
        events = events_by_key.get(key, [])

        has_consent = decision.get('consent', {}).get('research_data') is True
        revoked = key[0] in revoked_people
        if not has_consent or revoked:
            counts['excluded_no_consent'] += 1
            continue

        if key in conflicts:
            counts['conflicting_decisions'] += 1
            continue

        if decision.get('available') is not True:
            counts['excluded_unavailable'] += 1
            continue

        # Fail closed: a decision that does not say is_synthetic=False is not real.
        is_synthetic = decision.get('is_synthetic') is not False
        if is_synthetic and not include_synthetic:
            counts['excluded_synthetic'] += 1
            continue

        # A v2 event can be case-only. An explicit conflicting delivery ID
        # must never attach to this decision. Check *after* person-wide opt-out.
        linked = [
            event for event in events
            if event.get('delivery_id') is None or event['delivery_id'] == decision.get('delivery_id')
        ]
        counts['mismatched_delivery_events'] += len(events) - len(linked)
        # Earlier iOS delivery/engagement events lack this flag. Keep those
        # diagnostics but require explicit, matching provenance for benefit.
        verified = [e for e in linked if e.get('is_synthetic') is is_synthetic
                    or ('is_synthetic' not in e and e['event'] != 'benefit_check')]
        counts['unverified_events'] += len(linked) - len(verified)
        proximal_engagement, outcome_status, participant_benefit = _v2_outcome(
            decision, verified, now, window_sec,
        )

        if is_synthetic:
            counts['synthetic_cases'] += 1
        else:
            counts['real_cases'] += 1

        cases.append({
            'schema_version': 'v2',
            'case_id': decision['case_id'],
            'person_id': decision['person_id'],
            'delivery_id': decision.get('delivery_id'),
            'surface': decision['surface'],
            'decision_point_at': decision['decision_point_at'],
            'personal_history': dict(decision['personal_history']),
            'treatment_assigned': decision['treatment_assigned'],
            'assigned_probability': decision['assigned_probability'],
            'policy_mode': decision['policy_mode'],
            'candidate_ids': list(decision['candidate_ids']),
            'candidate_probabilities': dict(decision['candidate_probabilities']),
            'chosen_action_id': decision['chosen_action_id'],
            'intervention_type': decision['intervention_type'],
            'sim_predictions': dict(decision['sim_predictions']) if decision.get('sim_predictions') is not None else None,
            'policy_version': decision['policy_version'],
            'backend': decision['backend'],
            'fallback': decision['fallback'],
            'proximal_engagement': proximal_engagement,
            'participant_benefit': participant_benefit,
            'outcome_status': outcome_status,
            'is_synthetic': is_synthetic,
        })

    return {'cases': cases, 'counts': counts}


if __name__ == '__main__':
    for row in export_cases(sys.argv[1]):
        print(json.dumps(row, sort_keys=True, allow_nan=False))
