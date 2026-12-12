"""Prediction-vs-actual calibration for twin-simulated nudges (read-only).

Usage: python -m models.manager.product.calibration /private/cases.db > calibration.json

For every committed decision chosen by the twin simulation, pair the twin's
predicted score for the chosen candidate (0-10, scaled to 0-1) with the real
reaction label (export_cases.reaction_label v0.1: responded 1.0, engaged 0.5,
skipped or silent 0.0; open windows and unconfirmed deliveries are excluded,
never counted as failures). Reports counts, mean predicted, mean actual, mean
absolute gap, per-score-bin actual rate, and by twin_memory_count (0 vs >0) so
"more consented context" can be checked against the gap. No subject IDs or text
leave this module. It describes data; it validates nothing by itself.
"""
import json
import sqlite3
import sys
import time
from pathlib import Path

from .export_cases import reaction_label


def rows(path, now=None):
    now = time.time() if now is None else now
    with sqlite3.connect(Path(path).resolve().as_uri() + '?mode=ro', uri=True) as db:
        for (body,) in db.execute('SELECT body FROM cases'):
            d = json.loads(body)
            sel = d.get('selection') or {}
            if sel.get('method') != 'twin_sim':
                continue
            score = (sel.get('twin_sim_scores') or {}).get((d.get('chosen') or {}).get('id'))
            label, basis = reaction_label(d, now)
            if score is None or label is None or not d.get('send'):
                continue
            yield {'predicted': float(score) / 10.0, 'actual': label,
                   'memories': int(sel.get('twin_memory_count') or 0),
                   'language': (d.get('context') or {}).get('language') or 'unknown',
                   'region': (d.get('context') or {}).get('region') or 'unknown'}


def summarize(items):
    items = list(items)

    def block(xs):
        if not xs:
            return {'n': 0}
        n = len(xs)
        return {'n': n, 'mean_predicted': round(sum(x['predicted'] for x in xs) / n, 4),
                'mean_actual': round(sum(x['actual'] for x in xs) / n, 4),
                'mean_abs_gap': round(sum(abs(x['predicted'] - x['actual']) for x in xs) / n, 4)}
    bins = {}
    for x in items:
        b = min(int(x['predicted'] * 5), 4)  # 0-2,2-4,4-6,6-8,8-10
        bins.setdefault(b, []).append(x)
    return {'overall': block(items),
            'by_predicted_bin': {f'{b*2}-{b*2+2}': block(v) for b, v in sorted(bins.items())},
            'no_memories': block([x for x in items if x['memories'] == 0]),
            'with_memories': block([x for x in items if x['memories'] > 0]),
            'by_language': {lang: block([x for x in items if x['language'] == lang])
                            for lang in sorted({x['language'] for x in items})},
            'by_region': {rg: block([x for x in items if x['region'] == rg])
                          for rg in sorted({x['region'] for x in items})}}


if __name__ == '__main__':
    print(json.dumps(summarize(rows(sys.argv[1])), sort_keys=True))
