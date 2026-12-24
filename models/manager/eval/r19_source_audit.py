"""Read-only R-19 diagnostics for current sources. Exit 3 = HOLD, no DR inputs."""
from __future__ import annotations

import argparse
import fcntl
import json
import math
import os
from pathlib import Path

from models.manager.product.decision_records import _V2_SURFACES
from models.manager.product.export_cases import export_journal_cases

IOS_RESEARCH_V1 = 'research-v1-2026-12-11'


def _rows(stream):
    for line in stream:
        if line.strip():
            row = json.loads(line)
            if not isinstance(row, dict):
                raise ValueError('expected a record')
            yield row


def _ios(path: Path) -> dict:
    # The export drops consent_version. Hold the same shared lock across
    # export and lookup so concurrent withdrawal cannot change this snapshot.
    with path.open(encoding='utf-8') as journal:
        fcntl.flock(journal, fcntl.LOCK_SH)
        cases = export_journal_cases(path, include_synthetic=False)['cases']
        if not os.path.samestat(os.fstat(journal.fileno()), path.stat()):
            raise OSError('journal replaced')
        versions = {}
        for row in _rows(journal):
            if not row.get('person_id') or not row.get('record_id'):
                raise ValueError('not an ingested journal')
            if row.get('schema_version') != 'v2' or 'event' in row or 'treatment_assigned' not in row:
                continue
            versions[row['person_id'], row['case_id']] = row['consent'].get('consent_version')
    recognized = deterministic = 0
    for case in cases:
        if case['surface'] not in _V2_SURFACES:
            raise ValueError('wrong channel')
        if versions[case['person_id'], case['case_id']] == IOS_RESEARCH_V1:
            recognized += 1
            deterministic += case['policy_mode'] == 'deterministic'
    reason = 'consent_covers_timing_and_reactions_only'
    if not recognized:
        reason = 'unknown_consent_version' if cases else 'no_consented_v2_decisions'
    return {
        'reason': reason,
        'research_v1_decisions': recognized,
        'unknown_version_excluded': len(cases) - recognized,
        'deterministic': deterministic,
    }


def _comedy(path: Path) -> dict:
    audit = json.loads(path.read_text(encoding='utf-8'))
    if audit['schema'] != 'offline_blind_ballot_audit_v1' or audit['integrity'] != 'PASS':
        raise ValueError('not a ballot audit')
    human, synthetic, total = (audit[k] for k in ('human_declared_ballots', 'synthetic_ballots', 'total_ballots'))
    if any(type(n) is not int or n < 0 for n in (human, synthetic, total)) or human + synthetic != total:
        raise ValueError('inconsistent ballot counts')
    return {'reason': 'preferences_only', 'synthetic_ballots': synthetic, 'unverified_ballots': human}


def _live(path: Path) -> dict:
    windows = {}
    with path.open(encoding='utf-8') as stream:
        for row in _rows(stream):
            key, kind, synthetic = row['window_id'], row['record_type'], row['is_synthetic']
            if not isinstance(key, str) or not key.strip() or type(synthetic) is not bool:
                raise ValueError('invalid window')
            if kind == 'decision':
                if row['decision'] not in ('send', 'pass'):
                    raise ValueError('invalid decision')
            elif kind == 'outcome':
                seconds = row['followup_window_sec']
                if type(seconds) not in (int, float) or not 10 <= seconds <= 60:
                    raise ValueError('invalid observation window')
                for metric in ('observed_laugh_delta', 'observed_velocity_delta', 'observed_retention_delta'):
                    if type(row[metric]) not in (int, float) or not math.isfinite(row[metric]):
                        raise ValueError('invalid audience observation')
            else:
                raise ValueError('unknown telemetry')
            pair = windows.setdefault(key, {})
            if kind in pair or (pair and synthetic not in pair.values()):
                raise ValueError('duplicate or inconsistent window')
            pair[kind] = synthetic
    pairs = [pair['decision'] for pair in windows.values() if len(pair) == 2]
    return {
        'reason': 'audience_proxies_only',
        'synthetic_pairs': sum(pairs),
        'unverified_pairs': len(pairs) - sum(pairs),
        'unpaired_windows': len(windows) - len(pairs),
    }


def _inspect(path, reader) -> dict:
    if path is None:
        return {'status': 'not_supplied'}
    try:
        return {'status': 'unsupported', **reader(Path(path))}
    except OSError:
        return {'status': 'unavailable'}
    except (KeyError, TypeError, AttributeError, ValueError, OverflowError):
        return {'status': 'invalid'}


def audit_sources(*, ios_journal=None, comedy_audit=None, live_jsonl=None) -> dict:
    """No source currently supplies a consented, randomized benefit comparison."""
    sources = {
        'ios': _inspect(ios_journal, _ios),
        'comedy': _inspect(comedy_audit, _comedy),
        'youtube_live': _inspect(live_jsonl, _live),
    }
    for source in sources.values():
        source['participant_benefit'] = None
    return {'verdict': 'HOLD', 'sources': sources}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ios-journal', type=Path)
    parser.add_argument('--comedy-audit', type=Path)
    parser.add_argument('--live-jsonl', type=Path)
    print(json.dumps(audit_sources(**vars(parser.parse_args())), indent=2))
    raise SystemExit(3)
