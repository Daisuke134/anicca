"""Offline replay / inverse-propensity evaluation on logged twin-sim decisions.

Usage: python -m models.manager.product.replay /private/cases.db > replay.json

Each logged decision stores the candidate set, the chosen id, the logged
propensity b (selection.propensity) and the real reaction label. For a new
policy pi (here: greedy on the twin score, and uniform as a reference) the IPS
estimate is mean(w * y), w = min(pi(chosen) / b, CLIP). Reports the clip rate
and the effective sample size. Rows without a logged propensity are skipped, not
guessed. Describes data; validates nothing by itself.
"""
import json
import sqlite3
import sys
import time
from pathlib import Path

from .bandit import CLIP
from .export_cases import reaction_label


def logged(path, now=None):
    now = time.time() if now is None else now
    with sqlite3.connect(Path(path).resolve().as_uri() + '?mode=ro', uri=True) as db:
        for (body,) in db.execute('SELECT body FROM cases'):
            d = json.loads(body)
            sel = d.get('selection') or {}
            b = sel.get('propensity')
            scores = sel.get('twin_sim_scores')
            if sel.get('method') != 'twin_sim' or not b or not scores or not d.get('send'):
                continue
            label, _ = reaction_label(d, now)
            if label is None:
                continue
            elig = [c['id'] for c in d['candidates'] if (sel.get('eligibility') or {}).get(c['id'], c['kind'] != 'none')]
            yield {'chosen': d['chosen']['id'], 'b': float(b), 'y': 1.0 if label > 0 else 0.0,
                   'eligible': elig, 'scores': scores,
                   'language': (d.get('context') or {}).get('language') or 'unknown',
                   'region': (d.get('context') or {}).get('region') or 'unknown'}


def greedy(row):
    best = max(row['eligible'], key=lambda i: row['scores'].get(i, 0))
    return {i: (1.0 if i == best else 0.0) for i in row['eligible']}


def uniform(row):
    return {i: 1.0 / len(row['eligible']) for i in row['eligible']}


def ips(rows, policy, clip=CLIP):
    rows = list(rows)
    if not rows:
        return {'n': 0}
    ws = []
    for r in rows:
        w = policy(r).get(r['chosen'], 0.0) / r['b']
        ws.append(min(w, clip))
    clipped = sum(1 for r in rows if policy(r).get(r['chosen'], 0.0) / r['b'] > clip)
    num = sum(w * r['y'] for w, r in zip(ws, rows))
    den = sum(ws)
    ess = (den * den / sum(w * w for w in ws)) if den > 0 else 0.0
    return {'n': len(rows), 'ips': round(num / len(rows), 4),
            'snips': round(num / den, 4) if den > 0 else None,
            'clip_rate': round(clipped / len(rows), 4), 'ess': round(ess, 2)}


def report(rows):
    rows = list(rows)
    return {'logged_policy_mean_y': round(sum(r['y'] for r in rows) / len(rows), 4) if rows else None,
            'greedy_twin': ips(rows, greedy), 'uniform': ips(rows, uniform),
            'by_language': {lang: {'greedy_twin': ips([r for r in rows if r['language'] == lang], greedy),
                                   'uniform': ips([r for r in rows if r['language'] == lang], uniform)}
                            for lang in sorted({r['language'] for r in rows})}}


if __name__ == '__main__':
    print(json.dumps(report(logged(sys.argv[1])), sort_keys=True))
