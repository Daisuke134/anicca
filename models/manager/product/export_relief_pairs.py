"""Export the relief answers people gave on their own consented replies.

Each output line is one reply and what its person said afterwards
(better / same / worse), for measuring how often a reply left someone
feeling lighter. Unlabelled replies are not exported.

A line carries only the outcome, tags and times. It never carries the
message, the reply, the store's pseudonym or the store's sample id: `id`
(r1, r2, ...) and `person` (p1, p2, ...) are local to this export, so
splits by person still work but lines cannot be joined back to the store.
Exporting text needs its own purpose consent and an approved destination,
which do not exist yet, so this tool has no text option.

Rows with a missing owner, a malformed or non-finite time, a sample time in
the future or past retention, or an answer time outside [sample time, now]
are skipped and counted, never exported (fail closed).
An immediate self-report is not a measured symptom change or a causal effect.

Usage: python3 -m models.manager.product.export_relief_pairs <learning.jsonl> <out.jsonl>
Prints the counts as JSON.
"""
import json
import math
import os
import sys
import time

from .learning_store import RELIEF_VALUES, RETENTION_SECONDS


def _time(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        value = float(value)
    except OverflowError:  # an integer beyond float range is not a time
        return None
    return value if math.isfinite(value) else None


def _valid(row, now):
    if not row.get('owner') or not row.get('id'):
        return None
    at = _time(row.get('at'))
    outcome = row.get('outcome')
    if at is None or not isinstance(outcome, dict):
        return None
    labelled_at = _time(outcome.get('at'))
    relief = outcome.get('relief')
    if (relief not in RELIEF_VALUES or labelled_at is None
            or not 0 <= now - at <= RETENTION_SECONDS or not at <= labelled_at <= now):
        return None
    return at, labelled_at, relief


def export(store_path, out_path, now=None):
    if os.path.realpath(store_path) == os.path.realpath(out_path):
        raise ValueError('output must not be the learning store itself')
    now = time.time() if now is None else now
    rows = []
    if os.path.exists(store_path):
        with open(store_path, encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    row = json.loads(line)
                except ValueError:
                    continue
                if isinstance(row, dict):
                    rows.append(row)
    counts = {'samples': 0, 'labelled': 0, **{v: 0 for v in RELIEF_VALUES}, 'skipped_invalid': 0}
    people = {}
    with open(out_path, 'w', encoding='utf-8') as out:
        for row in rows:
            at = _time(row.get('at'))
            if at is not None and now - at > RETENTION_SECONDS:
                continue  # past retention: the store would have purged it
            counts['samples'] += 1
            if 'outcome' not in row:
                continue
            checked = _valid(row, now)
            if checked is None:
                counts['skipped_invalid'] += 1
                continue
            at, labelled_at, relief = checked
            counts['labelled'] += 1
            counts[relief] += 1
            person = people.setdefault(row['owner'], f'p{len(people) + 1}')
            out.write(json.dumps({'id': f"r{counts['labelled']}", 'person': person,
                                  'relief': relief, 'tags': row.get('tags', []),
                                  'at': at, 'labelled_at': labelled_at},
                                 ensure_ascii=False) + '\n')
    counts['people'] = len(people)
    counts['is_synthetic'] = False
    return counts


if __name__ == '__main__':
    if len(sys.argv) != 3:
        sys.exit('usage: export_relief_pairs <learning.jsonl> <out.jsonl>')
    print(json.dumps(export(sys.argv[1], sys.argv[2]), sort_keys=True))
