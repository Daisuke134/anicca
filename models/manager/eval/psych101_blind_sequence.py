"""Direct next-choice diagnostic over reused public Psych-101 development data.

Run with python -m models.manager.eval.psych101_blind_sequence --help.
Only the encoded key and a fixed prompt are needed by a model. The scorer
does not call a generator or write a participant-level report.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import hashlib
import json
import math
from pathlib import Path
import random
import string

from .behavior_bench import wilson_ci95
from .psych101_choice_bench import CHOICE_RE, _norm, cases_from_rows, fetch_sample_rows
from .psych101_history_model import verify_sample
from .psych101_study_holdout import family

LABELS = string.ascii_uppercase[:24]
SOURCE = ('https://huggingface.co/datasets/marcelbinz/Psych-101/resolve/'
          '611565c66395e2787cd7e3305149bb75dc138024/prompts_training.jsonl')
INPUT_SHA256 = 'a662a26a01567b8a5e622166069850559d874f8fbca578393e2b908d10e7b981'
ARMS = ('candidate', 'reference')
METHODS = ARMS + ('repeat', 'mode', 'transition')


def encode(context):
    visible = tuple(_norm(answer) for answer in CHOICE_RE.findall(context)[-24:])
    if not visible or not all(visible):
        raise ValueError('Missing visible choice')
    labels = tuple(dict.fromkeys(visible))
    return ''.join(LABELS[labels.index(answer)] for answer in visible), labels


def _reverse(key):
    alphabet = LABELS[:len(set(key))]
    if not 1 <= len(key) <= 24 or set(key) != set(alphabet):
        raise ValueError('Invalid choice sequence')
    return key.translate(str.maketrans(alphabet, alphabet[::-1]))


def prompt(key):
    _reverse(key)
    return ('Predict the next choice of this person from their recent choices. '
            'The letters are arbitrary labels. Reply with one previously seen letter only. '
            'Oldest to newest: ' + ' '.join(key))


def inputs(cases):
    if not cases or len({c.case_id for c in cases}) != len(cases):
        raise ValueError('Need unique cases')
    keys = set()
    for c in cases:
        key, _ = encode(c.context)
        keys.update([key, _reverse(key)])
    return sorted(keys)


def validate(key, vector):
    _reverse(key)
    if (not isinstance(vector, list) or len(vector) != len(set(key))
            or any(type(p) not in (int, float) or not 0 <= p <= 1 for p in vector)
            or abs(math.fsum(vector) - 1) > 1e-9):
        raise ValueError('Expected one normalized probability per observed label')


def load(path: Path, sha256: str, keys):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != sha256 or not data.endswith(b'\n'):
        raise ValueError('Changed or incomplete submission')
    rows = data.splitlines()
    if len(rows) != len(keys):
        raise ValueError('Wrong row count')
    distributions = {}
    for key, row in zip(keys, rows, strict=True):
        item = json.loads(row)
        if not isinstance(item, list) or len(item) != 2 or item[0] != key or key in distributions:
            raise ValueError('Unaligned submission')
        validate(key, item[1])
        distributions[key] = item[1]
    return distributions


def _mode(values):
    counts = Counter(values)
    return max(reversed(values), key=counts.__getitem__)


def _argmax(vector):
    return max(range(len(vector)), key=vector.__getitem__)


def _paired_interval(groups, left, right):
    rng = random.Random(101500)
    totals = [(v['n'], v[left] - v[right]) for _, v in sorted(groups.items())]
    draws = []
    for _ in range(20_000):
        sizes, differences = zip(*rng.choices(totals, k=len(totals)))
        draws.append(sum(differences) / sum(sizes))
    draws.sort()
    return [draws[499], draws[19499]]


def compare(cases, candidate, reference):
    keys = inputs(cases)
    for submission in (candidate, reference):
        if set(submission) != set(keys):
            raise ValueError('Different comparison inputs')
        for key in keys:
            validate(key, submission[key])
    hits = Counter(dict.fromkeys(METHODS, 0))
    paired = Counter(dict.fromkeys(('both', 'neither', 'candidate_only', 'reference_only'), 0))
    counts = {arm: Counter(normal=0, reverse=0, changed=0) for arm in ARMS}
    groups = defaultdict(Counter)
    ceiling = singleton = 0
    known = Counter(dict.fromkeys((*METHODS, "n"), 0))
    for case in cases:
        key, labels = encode(case.context)
        reverse_key = _reverse(key)
        gold = _norm(case.gold_choice)
        if not gold:
            raise ValueError('Missing final answer')
        ceiling += gold in labels
        singleton += len(labels) == 1
        next_values = [b for a, b in zip(key, key[1:]) if a == key[-1]]
        choices = (key[-1], _mode(key), _mode(next_values) if next_values else key[-1])
        correct = {m: int(labels[LABELS.index(x)] == gold)
                   for m, x in zip(METHODS[2:], choices, strict=True)}
        for arm, model in zip(ARMS, (candidate, reference), strict=True):
            left = model[key]
            right = model[reverse_key][::-1]
            pooled = [(p + q) / 2 for p, q in zip(left, right, strict=True)]
            normal, reverse = _argmax(left), _argmax(right)
            counts[arm].update(normal=int(labels[normal] == gold), reverse=int(labels[reverse] == gold),
                               changed=int(normal != reverse))
            correct[arm] = int(labels[_argmax(pooled)] == gold)
        if correct['candidate'] == correct['reference']:
            paired['both' if correct['candidate'] else 'neither'] += 1
        else:
            paired['candidate_only' if correct['candidate'] else 'reference_only'] += 1
        if len(labels) > 1 and gold in labels:
            known.update(n=1, **correct)
        hits.update(correct)
        groups[family(case)].update(n=1, **correct)
    n = len(cases)
    versus_repeat = {
        arm: dict(delta=(hits[arm] - hits["repeat"]) / n, ci95=_paired_interval(groups, arm, "repeat"))
        for arm in ARMS
    }
    return dict(n=n, known_multiple=dict(known), outside=n - ceiling, versus_repeat=versus_repeat,
                unique_sequences=len(keys), ceiling=ceiling, singleton=singleton,
                hits=dict(hits), orientation=counts, paired=dict(paired), studies=len(groups),
                delta=(hits['candidate'] - hits['reference']) / n, added_l3=0,
                ci95=_paired_interval(groups, *ARMS), wilson95={m: wilson_ci95(v, n) for m, v in hits.items()})


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    modes = cli.add_subparsers(dest='command', required=True)
    modes.add_parser('prepare').add_argument('destination', type=Path)
    score = modes.add_parser('score')
    for arm in ARMS:
        score.add_argument('--' + arm, type=Path, required=True)
        score.add_argument('--' + arm + '-sha256', required=True)
    args = cli.parse_args()
    rows, provenance = fetch_sample_rows(url=SOURCE)
    verify_sample(provenance)
    cases = cases_from_rows(rows, n=500, seed=0)
    keys = inputs(cases)
    payload = json.dumps(keys, separators=(',', ':')).encode()
    if hashlib.sha256(payload).hexdigest() != INPUT_SHA256:
        raise ValueError('Unexpected development inputs')
    if args.command == 'prepare':
        with args.destination.open('xb') as f:
            f.write(payload)
        return
    left = load(args.candidate, args.candidate_sha256, keys)
    right = load(args.reference, args.reference_sha256, keys)
    result = compare(cases, left, right)
    result.update(input_sha256=INPUT_SHA256, candidate_sha256=args.candidate_sha256,
                  reference_sha256=args.reference_sha256, suite='psych101-direct-24-dev-v1')
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
