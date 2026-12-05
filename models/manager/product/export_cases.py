"""Read-only ManagerBench JSONL projection of the committed private journal.

Usage: python -m models.manager.product.export_cases /private/cases.db > /private/cases.jsonl
Never writes to the source DB or invents negative outcomes for missing callbacks.
"""
import json
import sqlite3
import sys
import time
from datetime import datetime, timezone
from pathlib import Path


WINDOW_SEC = 1800
ENGAGED = {'notification_opened', 'app_opened', 'saved', 'shared'}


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


if __name__ == '__main__':
    for row in export_cases(sys.argv[1]):
        print(json.dumps(row, sort_keys=True, allow_nan=False))
