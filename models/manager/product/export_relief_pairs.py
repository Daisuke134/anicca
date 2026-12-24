"""Export consented chat replies that carry the person's own relief answer.

Each output line is one reply and what its person said afterwards
(better / same / worse), for measuring how often a reply left someone feeling
lighter and for training. Unlabelled replies are not exported.

By default a line carries only the outcome, tags and times: no message, no
reply and no store pseudonym. `person` is an index local to this export
(p1, p2, ...) so splits can still be made by person. `--with-text` adds the
already-masked message and reply, for training runs that need them.
An immediate self-report is not a measured symptom change or a causal effect.

Usage: python3 -m models.manager.product.export_relief_pairs <learning.jsonl> <out.jsonl> [--with-text]
Prints the counts as JSON.
"""
import json
import os
import sys
import time

from .learning_store import RELIEF_VALUES, RETENTION_SECONDS


def export(store_path, out_path, now=None, with_text=False):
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
    people = {}
    with open(out_path, 'w', encoding='utf-8') as out:
        for row in rows:
            outcome = row.get('outcome')
            relief = outcome.get('relief') if isinstance(outcome, dict) else None
            if relief not in RELIEF_VALUES or not row.get('id'):
                continue
            counts['labelled'] += 1
            counts[relief] += 1
            person = people.setdefault(row.get('owner'), f'p{len(people) + 1}')
            line = {'id': row['id'], 'person': person, 'relief': relief,
                    'tags': row.get('tags', []), 'at': row.get('at'),
                    'labelled_at': outcome.get('at')}
            if with_text:
                line['message'] = row.get('message')
                line['reply'] = row.get('reply')
            out.write(json.dumps(line, ensure_ascii=False) + '\n')
    counts['people'] = len(people)
    counts['with_text'] = bool(with_text)
    counts['is_synthetic'] = False
    return counts


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if a != '--with-text']
    if len(args) != 2 or len(sys.argv) - 1 - len(args) > 1:
        sys.exit('usage: export_relief_pairs <learning.jsonl> <out.jsonl> [--with-text]')
    print(json.dumps(export(args[0], args[1], with_text='--with-text' in sys.argv), sort_keys=True))
