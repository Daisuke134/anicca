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
The gate cannot authenticate the annotator or the files.

Best practice followed: Hamel Husain, validate-evaluator
(https://skills.sh/hamelsmu/evals-skills/validate-evaluator): binary
Pass/Fail labels from a domain expert, train 10-20% / dev 40-45% / test 40-45%,
about 50 Pass and 50 Fail per failure mode, iterate on dev, score test once.
Bias-corrected pass rates use validate_judge.compute_judge_calibration
(Rogan-Gladen).

Exit codes: 0 pass, 1 fail, 2 insufficient labels, 3 invalid or unverifiable input.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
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


def _validate(rows: list[dict]) -> None:
    seen = set()
    for index, r in enumerate(rows, 1):
        if not isinstance(r, dict) or set(r) - ALLOWED_KEYS:
            raise LabelError(f'row {index}: expected an ids-only label object')
        if r.get('labeler_kind') != 'human':
            raise LabelError(f'row {index}: labeler_kind must be "human"')
        if r.get('failure_mode') not in FAILURE_MODES:
            raise LabelError(f'row {index}: unknown failure_mode')
        if not isinstance(r.get('human_pass'), bool) or not isinstance(r.get('judge_pass'), bool):
            raise LabelError(f'row {index}: human_pass and judge_pass must be true/false')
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


def load_labels(path: Path) -> list[dict]:
    with Path(path).open(encoding='utf-8') as source:
        rows = [json.loads(line, object_pairs_hook=_unique_fields) for line in source if line.strip()]
    _validate(rows)
    return rows


def _check_source(rows: list[dict], journal: Path | None) -> None:
    if journal is None or not Path(journal).is_file():
        raise LabelError('unverifiable labels: provide the current decision journal with --journal')
    # Re-export on every evaluation so revocation invalidates even old labels.
    try:
        export = export_journal_cases(journal, include_synthetic=False)
        eligible = {
            trace_key(c['person_id'], c['case_id'])
            for c in export['cases'] if c['is_synthetic'] is False
        }
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        raise LabelError('cannot verify decision journal') from None
    if any(r['trace_id'] not in eligible for r in rows):
        raise LabelError('batch includes traces outside the current consented real journal export')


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
                  threshold: float = THRESHOLD, min_per_class: int = MIN_PER_CLASS) -> dict:
    _validate(rows)
    if rows:
        _check_source(rows, journal)
    modes, held_out = {}, {}
    for mode in FAILURE_MODES:
        mine = [r for r in rows if r['failure_mode'] == mode]
        by = {s: [r for r in mine if assign_split(r['trace_id']) == s] for s, _ in SPLITS}
        held_out[mode] = by['test']
        dev, test = _split_stats(by['dev']), _label_counts(by['test'])
        enough = all(min(split['n_pass'], split['n_fail']) >= min_per_class for split in (dev, test))
        modes[mode] = {'labels': len(mine), 'train': len(by['train']), 'dev': dev, 'test': test,
                       'enough_labels': enough}
    verdict = 'insufficient'
    if all(m['enough_labels'] for m in modes.values()):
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
    ap.add_argument('labels', type=Path, help='JSONL of human labels with judge verdicts (ids only)')
    ap.add_argument('--journal', type=Path, help='Current private v2 decision journal for nonempty labels')
    ap.add_argument('--out-json', type=Path)
    a = ap.parse_args(argv)
    try:
        if a.out_json:
            out = a.out_json
            for source in (a.labels, a.journal):
                if source and (out.resolve() == source.resolve() or (out.exists() and out.samefile(source))):
                    raise LabelError('report cannot overwrite an input')
        rows = load_labels(a.labels)
        report = evaluate_gate(rows, journal=a.journal)
    except (OSError, UnicodeError, json.JSONDecodeError):
        print('JUDGE_CALIBRATION_BAD_LABELS: unreadable or invalid JSONL', file=sys.stderr)
        return 3
    except LabelError as e:
        print(f'JUDGE_CALIBRATION_BAD_LABELS: {e}', file=sys.stderr)
        return 3
    text = json.dumps(report, ensure_ascii=False, indent=2)
    if a.out_json:
        a.out_json.write_text(text + '\n', encoding='utf-8')
    print(text)
    return {'pass': 0, 'fail': 1, 'insufficient': 2}[report['verdict']]


if __name__ == '__main__':
    raise SystemExit(main())
