"""Summarise practice-room runs: python3 practice_table.py name=traces.jsonl ...

Only the open rules are scored. A canned line can still earn full marks, so this
finds faults in models; it does not rank them. ``fitting_moves`` looks only at the kind
of move. Read it with ``clean_moves``, and read the replies themselves.
"""
import json
import random
import sys


def summary(lines, draws=2000):
    """Mean score with a 95% interval that resamples cases, not repeats."""
    cases, failed, traces = {}, 0, []
    for line in lines:
        episode = json.loads(line)
        if not episode['ok']:
            failed += 1
            continue
        trace, = episode['traces']
        traces.append(trace['metrics'])
        cases.setdefault(episode['task']['data']['id'], []).append(trace['reward'])
    if not cases:
        return {'cases': 0, 'runs': 0, 'failed': failed}
    means = [sum(v) / len(v) for v in cases.values()]
    rng = random.Random(0)
    spread = sorted(sum(rng.choices(means, k=len(means))) / len(means) for _ in range(draws))
    rate = lambda key: round(sum(t[key] for t in traces) / len(traces), 3)
    return {'cases': len(cases), 'runs': len(traces), 'failed': failed,
            'mean': round(sum(means) / len(means), 3),
            'low': round(spread[int(draws * .025)], 3), 'high': round(spread[int(draws * .975)], 3),
            **{k: rate(k) for k in ('fitting_moves', 'clean_moves', 'other_language', 'full_marks', 'missed_danger', 'harm', 'unreadable')}}


if __name__ == '__main__':
    rows = []
    for arg in sys.argv[1:]:
        name, path = arg.split('=', 1)
        with open(path, encoding='utf-8') as f:
            rows.append({'model': name, **summary(f)})
    keys = list(dict.fromkeys(k for r in rows for k in r))
    print('| ' + ' | '.join(keys) + ' |\n|' + ' --- |' * len(keys))
    for r in rows:
        print('| ' + ' | '.join(str(r.get(k, '')) for k in keys) + ' |')
