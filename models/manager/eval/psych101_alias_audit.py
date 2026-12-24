"""Binary Psych-101 development check on a second pair of arbitrary labels."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass
import hashlib
import json
import math
from pathlib import Path

from . import psych101_blind_sequence as direct

BINARY_SHA256 = '4f4970fd5c96e37c07be44913cf7b2a4cc43c9fd8c194c977442cfd6c5be1471'


def binary_keys(cases):
    return [k for k in direct.inputs(cases) if len(set(k)) == 2]


def cd_prompt(key):
    if set(key) != {'A', 'B'}:
        raise ValueError('Need a binary sequence')
    text = direct.prompt(key)
    prefix, sequence = text.rsplit(': ', 1)
    return prefix + ': ' + sequence.translate(str.maketrans('AB', 'CD'))


def transition(key):
    successors = [y for x, y in zip(key, key[1:]) if x == key[-1]]
    return 'AB'.index(direct._mode(successors) if successors else key[-1])


@dataclass(frozen=True)
class Decision:
    normal: int
    reverse: int
    pooled: int
    routed: int
    tv: float
    ties_normal: bool
    ties_reverse: bool
    ties_pooled: bool

    @property
    def flipped(self):
        return self.normal != self.reverse

    @property
    def fixed_first(self):
        return self.flipped and self.normal == 0

    @property
    def fixed_second(self):
        return self.flipped and self.normal == 1


def decide(key, left, reversed_submission):
    """Decode before comparing or breaking ties. No final outcome argument."""
    if set(key) != {'A', 'B'} or key[0] != 'A':
        raise ValueError('Need a canonical binary sequence')
    direct.validate(key, left)
    direct.validate(direct._reverse(key), reversed_submission)
    right = reversed_submission[::-1]
    summed = [a + b for a, b in zip(left, right, strict=True)]
    tv = math.fsum(abs(a - b) for a, b in zip(left, right, strict=True)) / 2
    a, b = direct._argmax(left), direct._argmax(right)
    return Decision(a, b, direct._argmax(summed), a if a == b else transition(key), tv,
                    left[0] == left[1], right[0] == right[1], summed[0] == summed[1])


def measure(cases, ab, cd):
    all_keys = direct.inputs(cases)
    binary = [k for k in all_keys if len(set(k)) == 2]
    if not binary or set(ab) != set(all_keys) or set(cd) != set(binary):
        raise ValueError('Incomplete or misaligned alias audit')
    for k in all_keys:
        direct.validate(k, ab[k])
    groups = defaultdict(Counter)
    totals = Counter()
    by_alphabet = {'AB': Counter(), 'CD': Counter()}
    distances = defaultdict(list)
    for case in cases:
        key, labels = direct.encode(case.context)
        if len(labels) != 2:
            continue
        flipped = direct._reverse(key)
        decisions = {name: decide(key, table[key], table[flipped])
                     for name, table in [('AB', ab), ('CD', cd)]}
        rule = transition(key)
        gold = direct._norm(case.gold_choice)
        if not gold:
            raise ValueError('Missing final answer')
        for name, d in decisions.items():
            counts = by_alphabet[name]
            distances[name].append(d.tv)
            counts.update(flips=int(d.flipped), fallback=int(d.flipped),
                          fixed_first=int(d.fixed_first), fixed_second=int(d.fixed_second),
                          ties_normal=int(d.ties_normal), ties_reverse=int(d.ties_reverse),
                          ties_pooled=int(d.ties_pooled))
            for attr in ('normal', 'reverse', 'pooled', 'routed'):
                counts[attr] += int(labels[getattr(d, attr)] == gold)
        first, second = decisions['AB'], decisions['CD']
        row = dict(n=1, outside=int(gold not in labels), transition=int(labels[rule] == gold),
                   routed=int(labels[second.routed] == gold), pooled=int(labels[second.pooled] == gold),
                   pooled_changed=int(first.pooled != second.pooled),
                   routed_changed=int(first.routed != second.routed))
        groups[direct.family(case)].update(row)
        totals.update(row)
    for name, counts in by_alphabet.items():
        counts['mean_tv'] = math.fsum(distances[name]) / totals['n']
    comparisons = {}
    for metric, a, b in [('route_pool', 'routed', 'pooled'),
                         ('route_transition', 'routed', 'transition'),
                         ('stability', 'pooled_changed', 'routed_changed')]:
        comparisons[metric] = dict(delta=(totals[a] - totals[b]) / totals['n'],
                                   ci95=direct._paired_interval(groups, a, b))
    return dict(n=totals['n'], outside=totals['outside'], unique=len(binary) // 2,
                studies=len(groups), transition=totals['transition'],
                pooled_changed=totals['pooled_changed'], routed_changed=totals['routed_changed'],
                comparison=comparisons, passes=all(c['ci95'][0] > 0 for c in comparisons.values()),
                **by_alphabet)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    commands.add_parser('prepare').add_argument('destination', type=Path)
    score = commands.add_parser('score')
    for arm in direct.ARMS:
        for pair in ('ab', 'cd'):
            flag = f'--{arm}-{pair}'
            score.add_argument(flag, required=True, type=Path)
            score.add_argument(flag + '-sha256', required=True)
    args = parser.parse_args()
    rows, provenance = direct.fetch_sample_rows(url=direct.SOURCE)
    direct.verify_sample(provenance)
    cases = direct.cases_from_rows(rows, n=500, seed=0)
    keys = {'ab': direct.inputs(cases), 'cd': binary_keys(cases)}
    for pair, digest in [('ab', direct.INPUT_SHA256), ('cd', BINARY_SHA256)]:
        payload = json.dumps(keys[pair], separators=(',', ':')).encode()
        if hashlib.sha256(payload).hexdigest() != digest:
            raise ValueError('Changed input set')
    if args.command == 'prepare':
        with args.destination.open('xb') as f:
            f.write(json.dumps(keys['cd'], separators=(',', ':')).encode())
        return
    result = dict(suite='psych101-binary-alias-dev-v1', added_l3=0,
                  input_sha256=BINARY_SHA256, submissions={}, arms={})
    for arm in direct.ARMS:
        tables = {}
        for pair, ordered in keys.items():
            name = f'{arm}_{pair}'
            digest = getattr(args, name + '_sha256')
            tables[pair] = direct.load(getattr(args, name), digest, ordered)
            result['submissions'][name] = digest
        result['arms'][arm] = measure(cases, **tables)
    print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))


if __name__ == '__main__':
    main()
