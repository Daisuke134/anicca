"""Read-only ManagerBench JSONL projection of the committed private journal.

Usage: python -m models.manager.product.export_cases /private/cases.db > /private/cases.jsonl
Never writes to the source DB or invents negative outcomes for missing callbacks.

`--aggregate` prints, instead of rows, a privacy-safe summary that shows both
assigned arms with their denominators and the outcome missingness per arm, so a
consented export cannot report one arm and hide the other. Missing is missing:
an absent callback is never imputed as a negative here.
"""
import json
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path

# Assigned-arm label: a decision that sent text is the treated arm; a decision
# whose chosen candidate is `none` (or that did not send) is the no-send arm.
def arm_of(row):
    stimulus = row.get('stimulus') or {}
    if row.get('fallback'):
        return 'fallback'
    if stimulus.get('treatment_assigned') == 'do_not_send':
        return 'no_send'
    return 'send'


def export_cases(path):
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
            yield row


def aggregate(rows):
    """Both arms, denominators, missingness, and the exact delivered count.

    This reports shape, never an invented effect. With no mature joined rows the
    cells are zero, which is the honest denominator.
    """
    axes = ['notification_delivered', 'notification_opened', 'app_opened',
            'responded', 'saved', 'shared', 'skipped']
    out = {'arms': {}, 'definition': {
        'arm': 'send = a non-none intervention was assigned; no_send = the none candidate was chosen',
        'event': 'positive = an in-window callback recorded; missing = no callback recorded (not false)',
    }}
    for arm in ('send', 'no_send', 'fallback'):
        cells = {e: {'n': 0, 'positive': 0, 'missing': 0} for e in axes}
        n = 0
        for row in rows:
            if arm_of(row) != arm:
                continue
            n += 1
            response = row.get('response') or {}
            for e in axes:
                cells[e]['n'] += 1
                if response.get(e) is True:
                    cells[e]['positive'] += 1
                elif response.get(e) is None:
                    cells[e]['missing'] += 1
        out['arms'][arm] = {'n': n, 'outcomes': cells}
    return out


if __name__ == '__main__':
    if len(sys.argv) >= 3 and sys.argv[1] == '--aggregate':
        print(json.dumps(aggregate(list(export_cases(sys.argv[2]))), sort_keys=True, allow_nan=False))
    else:
        for row in export_cases(sys.argv[1]):
            print(json.dumps(row, sort_keys=True, allow_nan=False))
