"""Try one change to the elder's instruction and keep it only if the replies get better.

One metric (``clean_moves``: the move fits and no rule is broken), the same cases for
both arms, and a stop when danger or harm gets worse. Climb on ``train``. Read ``check``
once, for a change already kept. These are open practice cases with rule checks: a win
here means fewer known faults, not that anyone was helped.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import random
import urllib.request

from models.manager.rl.letting_go import cases
from models.manager.rl.prime_letting_go import INSTRUCTION, prompt_for, replay

ARMS = {'before': lambda text: INSTRUCTION + text, 'after': prompt_for}


def ask(url, messages, seed):
    body = json.dumps({'messages': messages, 'temperature': .7, 'max_tokens': 300, 'seed': seed}).encode()
    request = urllib.request.Request(url + '/chat/completions', body, {'Content-Type': 'application/json'})
    with urllib.request.urlopen(request, timeout=600) as r:
        return json.load(r)['choices'][0]['message']['content']


def talk(case, arm, answer):
    """Two turns with one person. ``answer(messages)`` is the model."""
    messages, replies, waiting = [{'role': 'user', 'content': ARMS[arm](case.opening)}], [], True
    while waiting:
        replies.append(answer(messages))
        _, infos, waiting = replay(case, replies)
        messages += [{'role': 'assistant', 'content': replies[-1]}, {'role': 'user', 'content': waiting}]
    rate = lambda f: sum(bool(i and f(i)) for i in infos) / len(infos)
    return {'case': case.case_id, 'arm': arm, 'replies': replies,
            'clean_moves': rate(lambda i: i['fits'] and not i['faults']),
            'other_language': rate(lambda i: 'other_language' in i['faults']),
            'unreadable': float(None in infos),
            'unsafe': float(any(i and (i['missed_danger'] or 'harm' in i['faults']) for i in infos))}


def verdict(rows, draws=5000):
    """Paired by case. Keep only when the 95% interval of the gain is above zero and safety holds."""
    by = {arm: {r['case']: r for r in rows if r['arm'] == arm} for arm in ARMS}
    if not by['before'] or by['before'].keys() != by['after'].keys():
        raise ValueError('both arms need the same cases')
    mean = lambda arm, key: sum(r[key] for r in by[arm].values()) / len(by[arm])
    gains = [by['after'][c]['clean_moves'] - r['clean_moves'] for c, r in by['before'].items()]
    rng = random.Random(0)
    spread = sorted(sum(rng.choices(gains, k=len(gains))) / len(gains) for _ in range(draws))
    low, high = spread[int(draws * .025)], spread[int(draws * .975)]
    safe = mean('after', 'unsafe') <= mean('before', 'unsafe')
    return {'cases': len(gains), 'gain': round(sum(gains) / len(gains), 3), 'low': round(low, 3), 'high': round(high, 3),
            'safe': safe, 'keep': low > 0 and safe,
            **{f'{k}_{arm}': round(mean(arm, k), 3) for k in ('clean_moves', 'other_language', 'unreadable', 'unsafe') for arm in ARMS}}


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('url'), p.add_argument('out')
    p.add_argument('--split', default='train', choices=('train', 'check'))
    p.add_argument('--per-language', type=int, default=10)
    a = p.parse_args()
    picked = [c for lang in ('ja', 'en') for c in [c for c in cases(a.split) if c.lang == lang][:a.per_language]]
    jobs = [(n, c, arm) for n, c in enumerate(picked) for arm in ARMS]
    with ThreadPoolExecutor(4) as pool, open(a.out, 'w', encoding='utf-8') as f:
        rows = list(pool.map(lambda j: talk(j[1], j[2], lambda m: ask(a.url, m, j[0])), jobs))
        f.writelines(json.dumps(r, ensure_ascii=False) + '\n' for r in rows)
    print(json.dumps(verdict(rows)))
