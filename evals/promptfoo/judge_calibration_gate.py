"""R-11 gate: is the LLM judge trustworthy against human labels?

Input: one JSONL row per human-labelled trace, ids only (no trace text):
  {"trace_id": "...", "failure_mode": "intervention_quality|humor|safety",
   "labeler_kind": "human", "human_pass": true, "judge_pass": false}

Use --journal with the current trusted R-10 decision journal. A nonempty
batch is unverifiable without it. Derive each trace_id with trace_key inside
the trusted environment; never copy person_id or case_id into the label file.

Each trace goes to train / dev / test by a stable hash of its id (20/40/40).
Train rows are for the judge's few-shot examples, dev rows for iterating on the
judge prompt, and only the held-out test split is scored here. The gate passes
when, for every failure mode, dev and test each have 30 or more human Pass
and Fail labels and held-out test TPR and TNR are both >= 0.85 (spec v2.7 §13.2
R-11 and the Judge Calibration row). Wilson 95% intervals are reported next to
each rate. Until every mode has enough labels, test reports contain
only human label counts and no per-mode verdicts.

Rows must declare labeler_kind="human" and use only allowed fields.
Operators must supply independently collected labels and a trusted journal.
The gate requires participant-device delivery reports for every label.
They cannot establish independent exposure verification or text review permission.
The gate cannot authenticate the annotator or the files.

Best practice followed: Hamel Husain, validate-evaluator
(https://skills.sh/hamelsmu/evals-skills/validate-evaluator): binary
Pass/Fail labels from a domain expert, train 10-20% / dev 40-45% / test 40-45%,
about 50 Pass and 50 Fail per failure mode, iterate on dev, score test once.
Bias-corrected pass rates use validate_judge.compute_judge_calibration
(Rogan-Gladen).

With --counts-only or --judge-labels, omit judge_pass from the human file.
Count-only readiness is not a calibration verdict. Separate judge rows use
trace_id, failure_mode, judge_pass and one fixed judge_profile_id per mode.

Exit codes: 0 pass (ready in count mode), 1 fail, 2 insufficient labels,
3 invalid or unverifiable input. Use --review-cards CARDS --reviewer CODE
to collect independently authorized blind decisions on a private terminal.
Collection exit 0 means the session ended, never that the model passed.
"""
from __future__ import annotations

import argparse
import fcntl
import hashlib
import json
import math
import os
import random
import re
import stat
import sys
import time
from pathlib import Path

from evals.promptfoo.validate_judge import compute_judge_calibration
from models.manager.product.export_cases import export_journal_cases

FAILURE_MODES = ('intervention_quality', 'humor', 'safety')
THRESHOLD = 0.85
MIN_PER_CLASS = 30
SPLITS = (('train', 0.20), ('dev', 0.60), ('test', 1.0))
ALLOWED_KEYS = {'trace_id', 'failure_mode', 'labeler_kind', 'labeler_id', 'human_pass', 'judge_pass', 'labelled_at', 'note_code'}


class LabelError(ValueError):
    pass


def assign_split(trace_id: str) -> str:
    h = int(hashlib.sha256(trace_id.encode('utf-8')).hexdigest()[:12], 16) / float(16 ** 12)
    for name, upper in SPLITS:
        if h < upper:
            return name
    return 'test'


def wilson_interval(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))


def trace_key(person_id: str, case_id: str) -> str:
    """A case id is unique only within a person in the v2 decision journal."""
    pair = json.dumps([person_id, case_id], separators=(',', ':'))
    return hashlib.sha256(pair.encode('utf-8')).hexdigest()


def _validate(rows: list[dict], *, human_only: bool = False) -> None:
    seen = set()
    for index, r in enumerate(rows, 1):
        if not isinstance(r, dict) or set(r) - ALLOWED_KEYS:
            raise LabelError(f'row {index}: expected an ids-only label object')
        if r.get('labeler_kind') != 'human':
            raise LabelError(f'row {index}: labeler_kind must be "human"')
        if r.get('failure_mode') not in FAILURE_MODES:
            raise LabelError(f'row {index}: unknown failure_mode')
        if not isinstance(r.get('human_pass'), bool):
            raise LabelError(f'row {index}: human_pass must be true/false')
        if human_only and 'judge_pass' in r:
            raise LabelError(f'row {index}: expected a blind human label')
        if not human_only and not isinstance(r.get('judge_pass'), bool):
            raise LabelError(f'row {index}: judge_pass must be true/false')
        trace_id = r.get('trace_id')
        if not isinstance(trace_id, str) or not trace_id.strip():
            raise LabelError(f'row {index}: invalid trace_id')
        key = (r['failure_mode'], trace_id)
        if key in seen:
            raise LabelError(f'row {index}: duplicate trace_id for failure mode')
        seen.add(key)


def _unique_fields(pairs: list[tuple]) -> dict:
    row = dict(pairs)
    if len(row) != len(pairs):
        raise LabelError('duplicate field in label object')
    return row


def _read_rows(path: Path) -> list[dict]:
    with Path(path).open(encoding='utf-8') as source:
        return [json.loads(line, object_pairs_hook=_unique_fields) for line in source if line.strip()]


def load_labels(path: Path) -> list[dict]:
    rows = _read_rows(path)
    _validate(rows)
    return rows


def _join_judges(humans: list[dict], path: Path) -> list[dict]:
    _validate(humans, human_only=True)
    pending = {(r['failure_mode'], r['trace_id']): r for r in humans}
    profiles, joined = {}, []
    for index, row in enumerate(_read_rows(path), 1):
        if not isinstance(row, dict) or set(row) != {'failure_mode', 'trace_id', 'judge_pass', 'judge_profile_id'}:
            raise LabelError(f'judge row {index}: expected an ids-only judge verdict')
        mode, trace, profile = row['failure_mode'], row['trace_id'], row['judge_profile_id']
        if (mode not in FAILURE_MODES or not isinstance(trace, str) or
                not isinstance(profile, str) or not profile.strip() or
                not isinstance(row['judge_pass'], bool)):
            raise LabelError(f'judge row {index}: invalid verdict or profile')
        if profiles.setdefault(mode, profile) != profile:
            raise LabelError(f'judge row {index}: mixed profiles in one mode')
        human = pending.pop((mode, trace), None)
        if human is None:
            raise LabelError(f'judge row {index}: extra or repeated verdict')
        joined.append(dict(human, judge_pass=row['judge_pass']))
    if pending:
        raise LabelError('missing judge verdicts')
    return joined


def _check_source(rows: list[dict], journal: Path | None) -> None:
    if journal is None or not Path(journal).is_file():
        raise LabelError('unverifiable labels: provide the current decision journal with --journal')
    # Re-export on every evaluation so revocation invalidates even old labels.
    try:
        export = export_journal_cases(journal, include_synthetic=False, require_decisions=True)
        eligible = {
            trace_key(c['person_id'], c['case_id']): c['person_id']
            for c in export['cases'] if c['is_synthetic'] is False
            and c['delivery_confirmed']
        }
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        raise LabelError('cannot verify decision journal') from None
    person_splits = {}
    for row in rows:
        trace = row['trace_id']
        if trace not in eligible:
            raise LabelError('batch includes traces outside the current consented real journal export')
        split = assign_split(trace)
        if person_splits.setdefault(eligible[trace], split) != split:
            raise LabelError('one participant appears in multiple splits')


def _cards(path: Path) -> dict:
    from evals.promptfoo.trace_ingestor import scrub_pii

    if not path or path.is_symlink() or not path.is_file() or path.stat().st_mode & 0o077:
        raise LabelError('private review cards required')
    cards, material, rubrics = {}, {}, {}
    fields = {'trace_id', 'failure_mode', 'labeler_id', 'context', 'response',
              'rubric', 'review_allowed', 'expires_at'}
    for card in _read_rows(path):
        if (not isinstance(card, dict) or set(card) != fields
                or card['review_allowed'] is not True or type(card['expires_at']) is not int
                or card['expires_at'] <= time.time() or card['failure_mode'] not in FAILURE_MODES
                or not isinstance(card['trace_id'], str) or not re.fullmatch('[0-9a-f]{64}', card['trace_id'])
                or not isinstance(card['labeler_id'], str) or not re.fullmatch('[a-zA-Z0-9_-]{1,64}', card['labeler_id'])):
            raise LabelError('invalid or unauthorized review card')
        for text in (card['context'], card['response'], card['rubric']):
            if (not isinstance(text, str) or not text.strip() or scrub_pii(text) != text
                    or not text.replace('\n', '').isprintable()):
                raise LabelError('unsafe review text')
        if rubrics.setdefault(card['failure_mode'], card['rubric']) != card['rubric']:
            raise LabelError('mixed rubrics in one failure mode')
        pair = (card['context'], card['response'])
        if material.setdefault(card['trace_id'], pair) != pair:
            raise LabelError('conflicting material for one trace')
        key = (card['failure_mode'], card['trace_id'])
        if key in cards:
            raise LabelError('duplicate review assignment')
        cards[key] = card
    return cards


def _vote(card, passed):
    # Detect stale material and accidental edits. This is not a signature.
    binding = json.dumps([card, passed], sort_keys=True).encode()
    return dict(trace_id=card['trace_id'], failure_mode=card['failure_mode'],
                labeler_kind='human', labeler_id=card['labeler_id'], human_pass=passed,
                note_code='review-v1-' + hashlib.sha256(binding).hexdigest())


def _verify_votes(rows, cards):
    for row in rows:
        card = cards.get((row['failure_mode'], row['trace_id']))
        if not card or _vote(card, row['human_pass']) != {k: v for k, v in row.items() if k != 'judge_pass'}:
            raise LabelError('review assignment or vote changed')


def _collect(a):
    if (not sys.stdin.isatty() or not sys.stdout.isatty() or not a.review_cards
            or not a.journal or a.out_json or a.labels.resolve() in (a.journal.resolve(), a.review_cards.resolve())):
        raise LabelError('use a private live terminal, separate labels, review cards and journal')
    cards = _cards(a.review_cards)
    keys = [k for k, card in cards.items() if card['labeler_id'] == a.reviewer]
    if not keys:
        raise LabelError('no review assignment')
    random.SystemRandom().shuffle(keys)
    fd = os.open(a.labels, os.O_RDWR | os.O_CREAT | os.O_APPEND | os.O_NOFOLLOW | os.O_NONBLOCK, 0o600)
    with os.fdopen(fd, 'a+', encoding='utf-8') as out:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_mode & 0o077:
            raise LabelError('private regular label file required')
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        rows = _read_rows(a.labels)
        _validate(rows, human_only=True)
        _verify_votes(rows, cards)
        if rows:
            _check_source(rows, a.journal)
        done = {(r['failure_mode'], r['trace_id']) for r in rows}
        if out.tell():
            out.seek(out.tell() - 1)
            if out.read() != '\n':
                raise LabelError('incomplete label file')

        def recheck(card):
            _check_source([*rows, card], a.journal)
            if _cards(a.review_cards).get((card['failure_mode'], card['trace_id'])) != card:
                raise LabelError('review assignment changed')

        for key in keys:
            if key in done:
                continue
            card = cards[key]
            recheck(card)
            print(f"\n{card['failure_mode']}\n判定基準\n{card['rubric']}\n状況\n{card['context']}\n回答\n{card['response']}")
            while True:
                choice = input('合格 p / 不合格 f / 保留 s / 終了 q > ').strip().lower()
                if choice == 'q':
                    return 0
                if choice == 's':
                    break
                if choice not in ('p', 'f'):
                    continue
                verdict = '合格' if choice == 'p' else '不合格'
                if input(f'{verdict}で確定する場合だけ y > ').strip().lower() == 'y':
                    recheck(card)
                    rows.append(_vote(card, choice == 'p'))
                    out.write(json.dumps(rows[-1]) + '\n')
                    out.flush()
                    break
    return 0


def _label_counts(rows: list[dict]) -> dict:
    n_pass = sum(r['human_pass'] for r in rows)
    return {'n_pass': n_pass, 'n_fail': len(rows) - n_pass}


def _split_stats(rows: list[dict]) -> dict:
    human = [r['human_pass'] for r in rows]
    judge = [r['judge_pass'] for r in rows]
    out = _label_counts(rows)
    n_pass, n_fail = out['n_pass'], out['n_fail']
    if not rows:
        out.update(tpr=None, tnr=None)
        return out
    cal = compute_judge_calibration(human, judge)
    out.update(tpr=cal['tpr'] if n_pass else None, tnr=cal['tnr'] if n_fail else None,
               tpr_ci95=wilson_interval(cal['tp'], n_pass), tnr_ci95=wilson_interval(cal['tn'], n_fail),
               corrected_pass_rate=cal['corrected_pass_rate'])
    return out


def evaluate_gate(rows: list[dict], *, journal: Path | None = None,
                  threshold: float = THRESHOLD, min_per_class: int = MIN_PER_CLASS,
                  counts_only: bool = False, review_cards: Path | None = None) -> dict:
    _validate(rows, human_only=counts_only)
    if rows:
        bound = any(str(r.get('note_code', '')).startswith('review-v1-') for r in rows)
        _check_source(rows, journal)
        if bound or review_cards is not None:
            _verify_votes(rows, _cards(review_cards))
    modes, held_out = {}, {}
    for mode in FAILURE_MODES:
        mine = [r for r in rows if r['failure_mode'] == mode]
        by = {s: [r for r in mine if assign_split(r['trace_id']) == s] for s, _ in SPLITS}
        held_out[mode] = by['test']
        dev = _label_counts(by['dev']) if counts_only else _split_stats(by['dev'])
        test = _label_counts(by['test'])
        enough = all(min(split['n_pass'], split['n_fail']) >= min_per_class for split in (dev, test))
        modes[mode] = {'labels': len(mine), 'train': len(by['train']), 'dev': dev, 'test': test,
                       'enough_labels': enough}
    verdict = 'insufficient'
    ready = all(m['enough_labels'] for m in modes.values())
    if ready and counts_only:
        verdict = 'ready'
    elif ready:
        for mode, result in modes.items():
            test = _split_stats(held_out[mode])
            result['test'] = test
            result['passes'] = test['tpr'] >= threshold and test['tnr'] >= threshold
        verdict = 'pass' if all(m['passes'] for m in modes.values()) else 'fail'
    return {'verdict': verdict, 'threshold': threshold, 'min_per_class_on_test': min_per_class,
            'min_per_class_on_dev': min_per_class,
            'source_check': 'consented_v2_journal' if rows else 'no_labels',
            'split': '20/40/40 by sha256(trace_id)', 'modes': modes}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('labels', type=Path, help='Private human label JSONL (ids and votes only)')
    ap.add_argument('--journal', type=Path, help='Current private v2 decision journal for nonempty labels')
    separate = ap.add_mutually_exclusive_group()
    separate.add_argument('--counts-only', action='store_true', help='Check human label counts without scoring')
    separate.add_argument('--judge-labels', type=Path, help='Join independent judge verdicts for scoring')
    ap.add_argument('--review-cards', type=Path, help='Private pre-authorized review assignments')
    separate.add_argument('--reviewer', help='Collect confirmed decisions on a supervised terminal')
    ap.add_argument('--out-json', type=Path)
    a = ap.parse_args(argv)
    try:
        if a.reviewer is not None:
            return _collect(a)
        if a.out_json:
            out = a.out_json
            for source in (a.labels, a.journal, a.judge_labels, a.review_cards):
                if source and (out.resolve() == source.resolve() or (out.exists() and out.samefile(source))):
                    raise LabelError('report cannot overwrite an input')
        rows = _read_rows(a.labels)
        if a.judge_labels:
            rows = _join_judges(rows, a.judge_labels)
        report = evaluate_gate(rows, journal=a.journal, counts_only=a.counts_only, review_cards=a.review_cards)
    except (OSError, EOFError, UnicodeError, json.JSONDecodeError):
        print('JUDGE_CALIBRATION_BAD_LABELS: unreadable or invalid JSONL', file=sys.stderr)
        return 3
    except LabelError as e:
        print(f'JUDGE_CALIBRATION_BAD_LABELS: {e}', file=sys.stderr)
        return 3
    text = json.dumps(report, ensure_ascii=False, indent=2)
    if a.out_json:
        a.out_json.write_text(text + '\n', encoding='utf-8')
    print(text)
    return {'pass': 0, 'ready': 0, 'fail': 1, 'insufficient': 2}[report['verdict']]


if __name__ == '__main__':
    raise SystemExit(main())
