"""Export consented chat replies that carry the person's own relief answer.

Each output line is one reply and what its person said afterwards
(better / same / worse), ready for training and for measuring how often a
reply left someone feeling lighter. Unlabelled replies are not exported.
The person field is the store's pseudonym, kept so splits can be made by person.

Usage: python3 -m models.manager.product.export_relief_pairs <learning.jsonl> <out.jsonl>
Prints the counts as JSON.
"""
import json
import os
import sys
import time

from .learning_store import RELIEF_VALUES, RETENTION_SECONDS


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
                # The store purges lazily on writes; never export past retention.
                if now - float(row.get('at', 0)) <= RETENTION_SECONDS:
                    rows.append(row)
    counts = {'samples': len(rows), 'labelled': 0, **{v: 0 for v in RELIEF_VALUES}}
    people = set()
    with open(out_path, 'w', encoding='utf-8') as out:
        for row in rows:
            outcome = row.get('outcome')
            relief = outcome.get('relief') if isinstance(outcome, dict) else None
            if relief not in RELIEF_VALUES or not row.get('id'):
                continue
            counts['labelled'] += 1
            counts[relief] += 1
            people.add(row.get('owner'))
            out.write(json.dumps({
                'id': row['id'], 'person': row.get('owner'), 'message': row.get('message'),
                'reply': row.get('reply'), 'relief': relief, 'tags': row.get('tags', []),
                'at': row.get('at'), 'labelled_at': outcome.get('at'),
            }, ensure_ascii=False) + '\n')
    counts['people'] = len(people)
    counts['is_synthetic'] = False
    return counts


if __name__ == '__main__':
    if len(sys.argv) != 3:
        sys.exit('usage: export_relief_pairs <learning.jsonl> <out.jsonl>')
    print(json.dumps(export(sys.argv[1], sys.argv[2]), sort_keys=True))
