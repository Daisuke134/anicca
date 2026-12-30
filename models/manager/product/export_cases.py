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
import subprocess
import sys
import time
from contextlib import ExitStack, closing, contextmanager
from datetime import datetime, timezone
from pathlib import Path


WINDOW_SEC = 1800
ENGAGED = {'notification_opened', 'app_opened', 'saved', 'shared'}
POSITIVE_EVENTS = {'responded', 'completed_step', 'thumbs_up'}
NEGATIVE_EVENTS = {'skipped', 'dismissed', 'thumbs_down'}
DELIVERY_EVENTS = {'notification_delivered', 'shown'}


def _eligible_observations(decision, now):
    start = decision['decision_point_at']
    cutoff = min(now, start + WINDOW_SEC)
    observed = [o for o in decision['observations']
                if o.get('in_window') is True and type(o.get('observed_at')) in (int, float)
                and start <= o['observed_at'] <= cutoff]
    if 'push_state' not in decision.get('context', {}):
        return observed
    if decision.get('send') is not True:
        return []
    observed = [o for o in observed if o['event'] != 'notification_delivered' or o.get('origin') == 'sender']
    # APNs acceptance is a handoff, not proof of display. Callback order can differ.
    receipt = min((o['observed_at'] for o in observed if o['event'] == 'notification_delivered'),
                  default=None)
    if receipt is None:
        return []
    return [o for o in observed if o['observed_at'] >= receipt]


def reaction_label(decision, now):
    """Sender reactions require a verified handoff. App-only cases use the assignment window."""
    return _reaction_label(_eligible_observations(decision, now), decision['decision_point_at'], now)


def _reaction_label(observations, start, now):
    if not observations:
        return None, 'delivery_unconfirmed'
    in_window = {o['event'] for o in observations}
    if 'responded' in in_window:
        return 1.0, 'responded_in_window'
    if in_window & ENGAGED:
        return 0.5, 'engaged_in_window'
    if 'notification_delivered' not in in_window:
        return None, 'delivery_unconfirmed'
    if 'skipped' in in_window:
        return 0.0, 'skipped_after_delivery'
    if now >= start + WINDOW_SEC:
        return 0.0, 'no_reaction_after_delivery'
    return None, 'window_open'


def export_cases(path, now=None):
    now = time.time() if now is None else now
    with sqlite3.connect(Path(path).resolve().as_uri() + '?mode=ro', uri=True) as db:
        for (body,) in db.execute('SELECT body FROM cases ORDER BY subject,id'):
            decision = json.loads(body)
            row = decision.get('managerbench_case')
            if row is None:
                continue  # Legacy rows lack the new conditioning/provenance contract.
            start = decision['decision_point_at']
            if start > now:
                continue
            observations = _eligible_observations(decision, now)
            row['response'] = {}
            for observation in observations:
                event = observation['event']
                row['response'][event] = True
                stamp = datetime.fromtimestamp(observation['observed_at'], timezone.utc).isoformat(timespec='seconds')
                key = event + '_at'
                row['response'][key] = min(row['response'].get(key, stamp), stamp)
            row['label'], row['label_basis'] = _reaction_label(observations, start, now)
            yield row


def _v2_outcome(decision, events, now, window_sec):
    decision_at = decision.get('decision_point_at')
    times = [decision_at, now, window_sec, *(e.get('observed_at') for e in events)]
    if any(type(t) not in (int, float) or not math.isfinite(t) for t in times) or window_sec < 0:
        raise ValueError('invalid observation time')
    end = decision_at + window_sec
    cutoff = min(now, end)
    in_window = [e for e in events if decision_at <= e['observed_at'] <= cutoff]

    # Journal order is callback order. Use the earliest linked receipt in event
    # time, including a rating in the same whole second as that receipt.
    treated = decision['treatment_assigned']
    delivered_at = min(
        (e['observed_at'] for e in in_window if e['event'] in DELIVERY_EVENTS),
        default=None,
    ) if treated else None

    # Preserve the assignment-based endpoint for both arms, even if delivery
    # failed. If the latest score predates delivery, all earlier ones do too.
    ratings = [e for e in in_window if e['event'] == 'benefit_check'
               and type(e.get('benefit_score')) in (int, float) and 0 <= e['benefit_score'] <= 1]
    latest_at = max((e['observed_at'] for e in ratings), default=None)
    scores = {float(e['benefit_score']) for e in ratings if e['observed_at'] == latest_at}
    score = next(iter(scores)) if len(scores) == 1 else None
    exposed = delivered_at is not None and latest_at is not None and latest_at >= delivered_at
    engagement, status = _v2_engagement(in_window, treated, delivered_at, now < end)
    return {
        'proximal_engagement': engagement,
        'outcome_status': status,
        'participant_benefit': score,
        'benefit_conflict': len(scores) > 1,
        'delivery_confirmed': delivered_at is not None,
        'post_exposure_benefit': score if exposed else None,
    }


def _v2_engagement(in_window, treated, delivered_at, window_open):
    if treated and delivered_at is None:
        return None, 'delivery_unconfirmed'
    if window_open:
        return None, 'window_open'
    if not treated:
        in_window_names = {e['event'] for e in in_window}
        if in_window_names & POSITIVE_EVENTS:
            return 1.0, 'control_observed'
        if in_window_names & ENGAGED:
            return 0.5, 'control_observed'
        if in_window_names & NEGATIVE_EVENTS:
            return 0.0, 'control_observed'
        return None, 'control_unobserved'

    reactions = {e['event'] for e in in_window if e['observed_at'] >= delivered_at}
    if reactions & POSITIVE_EVENTS:
        return 1.0, 'responded_in_window'
    if reactions & ENGAGED:
        return 0.5, 'engaged_in_window'
    if reactions & NEGATIVE_EVENTS:
        return 0.0, 'skipped_after_delivery'
    return 0.0, 'no_reaction_after_delivery'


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


def _check_erasure_intents(db):
    # The intent may commit before decision_repair or the journal marker.
    objects = db.execute("SELECT type, rootpage FROM main.sqlite_master "
                         "WHERE name='erasure_intents' COLLATE NOCASE").fetchall()
    if not objects:  # Legacy store predating both erasure scopes.
        return
    if len(objects) != 1 or objects[0][0] != 'table' or not objects[0][1]:
        raise OSError('invalid erasure intent table')
    # An empty view or incompatible table cannot certify a clean snapshot.
    columns = [(name.lower(), kind.upper(), required, pk, hidden)
               for _, name, kind, required, _, pk, hidden
               in db.execute('PRAGMA main.table_xinfo(erasure_intents)')]
    if columns != [('subject', 'TEXT', 1, 1, 0), ('scope', 'TEXT', 1, 2, 0),
                   ('profiles', 'INTEGER', 1, 0, 0), ('twin', 'INTEGER', 1, 0, 0),
                   ('token', 'BLOB', 1, 0, 0)]:
        raise OSError('invalid erasure intent schema')
    # Every row is pending, including malformed rows and learning resets.
    if db.execute('SELECT 1 FROM main.erasure_intents LIMIT 1').fetchone():
        raise OSError('erasure pending')


def _check_account_deletions(journal, people):
    # Account deletion may commit before any journal marker is durable.
    # Check after reading the journal, while still holding its shared lock.
    suffix = '.decision-records.jsonl'
    if not journal.name.endswith(suffix):
        return
    path = Path(str(journal).removesuffix(suffix))
    if not _present(path):  # legacy stand-alone journal
        return
    before = path.lstat()
    if before.st_nlink != 1 or not stat.S_ISREG(before.st_mode):
        raise OSError('invalid account store')
    # Opening a WAL database even mode=ro may create sidecars. Check the
    # rollback-journal header first. A raw open/close in this process would
    # drop POSIX locks held by other SQLite connections in this worker.
    probe = """
import os, sys
fd = os.open(sys.stdin.buffer.read(), os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
sys.exit(0 if os.read(fd, 20)[18:20] == bytes((1, 1)) else 1)
"""
    try:
        result = subprocess.run([sys.executable, '-I', '-S', '-c', probe],
                                input=os.fsencode(path), timeout=2,
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except subprocess.TimeoutExpired as error:
        raise OSError('account check timed out') from error
    if result.returncode or not os.path.samestat(before, path.lstat()):
        raise OSError('unsupported or changed account store')
    url = path.absolute().as_uri() + '?mode=ro'
    try:
        with closing(sqlite3.connect(url, uri=True, timeout=0)) as db:
            db.execute('BEGIN')
            _check_erasure_intents(db)
            if db.execute("SELECT 1 FROM sqlite_master WHERE name='decision_repair' COLLATE NOCASE").fetchone():
                if db.execute('SELECT 1 FROM decision_repair LIMIT 1').fetchone():
                    raise OSError('account deletion pending')
            for (subject,) in db.execute('SELECT subject FROM deleted'):
                if not isinstance(subject, str) or not subject or subject.strip() != subject or subject in people:
                    raise OSError('unresolved account deletion')
    except sqlite3.Error as error:
        raise OSError('account state unavailable') from error
    info = path.lstat()
    if info.st_nlink != 1 or not os.path.samestat(info, before):
        raise OSError('account store changed')


def export_journal_cases(path, now=None, include_synthetic=False, window_sec=WINDOW_SEC,
                         *, require_decisions=False, verify_forecast=None):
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
        'excluded_future': 0,
        'mismatched_delivery_events': 0,
        'conflicting_decisions': 0,
        'synthetic_rows_excluded': 0,
        'revoked_rows_excluded': 0,
        'unverified_events': 0,
        'unmatched_events': 0,
        'unmatched_cases': 0,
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
                if verify_forecast and key in events_by_key and key not in decisions:
                    conflicts.add(key)
                row.pop('record_id', None)
                if decisions.setdefault(key, row) != row:
                    conflicts.add(key)

        _check_account_deletions(journal_path, rows_by_person)

    if require_decisions and not decisions:
        raise ValueError('no v2 decision evidence')

    # Consent withdrawal applies to the person, not just the case it was sent
    # with (R-10: opt-out excluded from every count).
    revoked_people = {
        person for (person, _case), evs in events_by_key.items()
        if any(e.get('event') == 'consent_revoked' for e in evs)
    }

    # Count missing assignments only after reading the entire snapshot. These
    # callbacks have no decision proving consent, so never create a case or
    # infer an outcome. Legacy iOS engagement events omit is_synthetic.
    for key, events in events_by_key.items():
        if key in decisions or key[0] in revoked_people:
            continue
        n = sum(1 for event in events if include_synthetic
                or event.get('is_synthetic', False) is False)
        if n:
            counts['unmatched_cases'] += 1
            counts['unmatched_events'] += n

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
        # Earlier iOS delivery/engagement events lack this flag. Keep those
        # diagnostics but require explicit, matching provenance for benefit.
        verified = [e for e in linked if e.get('is_synthetic') is is_synthetic
                    or ('is_synthetic' not in e and e['event'] != 'benefit_check')]
        # Validate timestamps before deferring a decision. A later withdrawal
        # still excludes this person's entire history, even for earlier cutoffs.
        outcome = _v2_outcome(decision, verified, now, window_sec)
        if decision['decision_point_at'] > now:
            counts['excluded_future'] += 1
            continue

        counts['mismatched_delivery_events'] += len(events) - len(linked)
        counts['unverified_events'] += len(linked) - len(verified)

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
            **({'forecast_verified': verify_forecast(decision)} if verify_forecast else {}),
            **outcome,
            'is_synthetic': is_synthetic,
        })

    return {'cases': cases, 'counts': counts}


if __name__ == '__main__':
    for row in export_cases(sys.argv[1]):
        print(json.dumps(row, sort_keys=True, allow_nan=False))
