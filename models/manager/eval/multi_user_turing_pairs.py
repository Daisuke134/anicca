"""Offline synthetic fixtures for the paired Multi-User Turing protocol.

https://persimmon.humansand.ai/blog/persimmon.html#multi-user-turing-test
A judge sees two k=8 continuations of one shared prefix without answer labels.
The separate answer key belongs to the scorer, not the judge. This module
does not choose a judge/model, allow real transcripts, or produce benchmark ranks.
"""
from __future__ import annotations

from copy import deepcopy
import hashlib
import json
import random
import re
from typing import Any, Sequence

from models.manager.eval.behavioral_extensions import score_behavioral_extensions

_K = 8
_ID = re.compile(r'[A-Za-z0-9_-]{1,80}')
_SPEAKER = re.compile(r'S[1-9][0-9]?')
_TRIAL_KEYS = {'case_id', 'prefix', 'reference', 'candidate'}
_COMPLETION_KEYS = {'prefix_sha256', 'turns'}


def _turns(value: Any, *, count: int | None = None) -> list[list[str]]:
    if not isinstance(value, list) or not value or (count is not None and len(value) != count):
        raise ValueError('expected a nonempty transcript and exactly k=8 completion turns')
    if any(
        not isinstance(row, list) or len(row) != 2
        or not isinstance(row[0], str) or not _SPEAKER.fullmatch(row[0])
        or not isinstance(row[1], str) or not row[1].strip()
        for row in value
    ):
        raise ValueError('expected [opaque speaker label, nonempty fixture text] turns')
    return value


def transcript_hash(turns: list[list[str]]) -> str:
    """Hash exact ordered speaker labels and text, without normalizing content."""
    payload = json.dumps(_turns(turns), ensure_ascii=False, separators=(',', ':'))
    return hashlib.sha256(payload.encode('utf-8')).hexdigest()


def freeze_fixture_pairs(
    fixtures: Sequence[dict[str, Any]], *, seed: int,
) -> tuple[list[dict[str, Any]], dict[str, dict[str, str]]]:
    """Return separately deliverable synthetic judge packets and private answer keys."""
    if not fixtures or type(seed) is not int:
        raise ValueError('fixture cases and an integer seed are required')
    rows = {}
    seen_prefixes = set()
    for row in fixtures:
        if not isinstance(row, dict) or set(row) != _TRIAL_KEYS:
            raise ValueError('invalid fixture case shape')
        case_id = row['case_id']
        if not isinstance(case_id, str) or not _ID.fullmatch(case_id) or case_id in rows:
            raise ValueError('case IDs must be unique opaque fixture identifiers')
        prefix_sha = transcript_hash(row['prefix'])
        if prefix_sha in seen_prefixes:
            raise ValueError('a prefix cannot be counted twice in one fixture cohort')
        seen_prefixes.add(prefix_sha)
        for name in ('reference', 'candidate'):
            completion = row[name]
            if not isinstance(completion, dict) or set(completion) != _COMPLETION_KEYS:
                raise ValueError('invalid completion shape')
            if completion['prefix_sha256'] != prefix_sha:
                raise ValueError('completion does not bind the shared frozen prefix')
            _turns(completion['turns'], count=_K)
        if row['reference']['turns'] == row['candidate']['turns']:
            raise ValueError('identical completions cannot test discrimination')
        rows[case_id] = row

    order = sorted(rows)
    rng = random.Random(seed)
    rng.shuffle(order)
    sides = ['AB'[i % 2] for i in range(len(order))]
    if rng.randrange(2):
        sides = ['B' if side == 'A' else 'A' for side in sides]
    rng.shuffle(sides)
    packets = []
    keys = {}
    for case_id, human_side in zip(order, sides, strict=True):
        row = rows[case_id]
        pair_id = hashlib.sha256(f'mutt-fixture-v1:{seed}:{case_id}'.encode()).hexdigest()
        reference = row['reference']['turns']
        candidate = row['candidate']['turns']
        option_a, option_b = (reference, candidate) if human_side == 'A' else (candidate, reference)
        # Keep a fixed serializer-visible field order independently of the hidden label.
        packet = {
            'pair_id': pair_id,
            'prefix': deepcopy(row['prefix']),
            'A': deepcopy(option_a),
            'B': deepcopy(option_b),
        }
        packets.append(packet)
        keys[pair_id] = {'case_id': case_id, 'human_side': human_side}
    return packets, keys


def score_fixture_pairs(
    private_key: dict[str, dict[str, str]], votes: Sequence[dict[str, str]], *, model_id: str,
) -> dict[str, Any]:
    """Score a complete local fixture replay; absence is never a zero score."""
    if not private_key or not isinstance(model_id, str) or not _ID.fullmatch(model_id):
        raise ValueError('expected an opaque model fixture ID and a nonempty frozen key')
    if not votes:
        return {'state': 'UNMEASURED', 'scored_pairs': 0, 'score': None}
    answers = {}
    for vote in votes:
        if not isinstance(vote, dict) or set(vote) != {'pair_id', 'selected'}:
            raise ValueError('expected a blind A/B vote')
        pid = vote['pair_id']
        if not isinstance(pid, str) or pid not in private_key or pid in answers:
            raise ValueError('unknown or duplicate blind vote')
        answers[pid] = vote['selected']
    if set(answers) != set(private_key):
        raise ValueError('incomplete blind vote batch')
    rows = [{
        'case_id': item['case_id'], 'model_id': model_id, 'source_dataset': 'fixture',
        'is_synthetic': True, 'slice_name': 'multi_user_turing',
        'human_side': item['human_side'], 'judge_human_side': answers[pid],
    } for pid, item in private_key.items()]
    score = score_behavioral_extensions(rows)['by_slice']['multi_user_turing']
    return {'state': 'SYNTHETIC_DIAGNOSTIC', 'scored_pairs': len(rows), 'score': score}
