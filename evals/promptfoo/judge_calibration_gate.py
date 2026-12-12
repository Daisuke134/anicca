"""R-11 gate: is the LLM judge trustworthy against human labels?

Input: one JSONL row per human-labelled trace, ids only (no trace text):
  {"trace_id": "...", "failure_mode": "intervention_quality|humor|safety",
   "labeler_kind": "human", "human_pass": true, "judge_pass": false}

Each trace goes to train / dev / test by a stable hash of its id (20/40/40).
Train rows are for the judge's few-shot examples, dev rows for iterating on the
judge prompt, and only the held-out test split is scored here. The gate passes
when, for every failure mode, the test split has at least 30 human Pass and 30
human Fail labels and the judge's TPR and TNR are both >= 0.85 (spec v2.7 §13.2
R-11 and the Judge Calibration row). Wilson 95% intervals are reported next to
each rate.

Rules: a label written by a model is never counted as a human label
(labeler_kind must be "human"), and rows that carry trace text are refused so
the label file stays anonymised.

Best practice followed: Hamel Husain, validate-evaluator
(https://skills.sh/hamelsmu/evals-skills/validate-evaluator): binary
Pass/Fail labels from a domain expert, train 10-20% / dev 40-45% / test 40-45%,
about 50 Pass and 50 Fail per failure mode, iterate on dev, score test once.
Bias-corrected pass rates use validate_judge.compute_judge_calibration
(Rogan-Gladen).

Exit codes: 0 pass, 1 fail, 2 insufficient labels, 3 bad label file.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

from evals.promptfoo.validate_judge import compute_judge_calibration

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


def load_labels(path: Path) -> list[dict]:
    rows, seen = [], set()
    for ln, line in enumerate(Path(path).read_text(encoding='utf-8').splitlines(), 1):
        if not line.strip():
            continue
        r = json.loads(line)
        extra = set(r) - ALLOWED_KEYS
        if extra:
            raise LabelError(f'line {ln}: fields {sorted(extra)} not allowed; keep ids only, no trace text')
        if r.get('labeler_kind') != 'human':
            raise LabelError(f'line {ln}: labeler_kind must be "human"; model labels are not ground truth')
        if r.get('failure_mode') not in FAILURE_MODES:
            raise LabelError(f'line {ln}: unknown failure_mode {r.get("failure_mode")!r}')
        if not isinstance(r.get('human_pass'), bool) or not isinstance(r.get('judge_pass'), bool):
            raise LabelError(f'line {ln}: human_pass and judge_pass must be true/false')
        key = (r['failure_mode'], str(r.get('trace_id', '')))
        if not key[1] or key in seen:
            raise LabelError(f'line {ln}: missing or duplicate trace_id {key[1]!r}')
        seen.add(key)
        rows.append(r)
    return rows


def _split_stats(rows: list[dict]) -> dict:
    human = [r['human_pass'] for r in rows]
    judge = [r['judge_pass'] for r in rows]
    n_pass = sum(human)
    n_fail = len(human) - n_pass
    out = {'n_pass': n_pass, 'n_fail': n_fail}
    if not rows:
        out.update(tpr=None, tnr=None)
        return out
    cal = compute_judge_calibration(human, judge)
    out.update(tpr=cal['tpr'] if n_pass else None, tnr=cal['tnr'] if n_fail else None,
               tpr_ci95=wilson_interval(cal['tp'], n_pass), tnr_ci95=wilson_interval(cal['tn'], n_fail),
               corrected_pass_rate=cal['corrected_pass_rate'])
    return out


def evaluate_gate(rows: list[dict], *, threshold: float = THRESHOLD, min_per_class: int = MIN_PER_CLASS) -> dict:
    modes, verdicts = {}, []
    for mode in FAILURE_MODES:
        mine = [r for r in rows if r['failure_mode'] == mode]
        by = {s: [r for r in mine if assign_split(str(r['trace_id'])) == s] for s, _ in SPLITS}
        dev, test = _split_stats(by['dev']), _split_stats(by['test'])
        enough = test['n_pass'] >= min_per_class and test['n_fail'] >= min_per_class
        ok = enough and test['tpr'] >= threshold and test['tnr'] >= threshold
        verdicts.append('pass' if ok else ('insufficient' if not enough else 'fail'))
        modes[mode] = {'labels': len(mine), 'train': len(by['train']), 'dev': dev, 'test': test,
                       'enough_labels': enough, 'passes': ok}
    verdict = 'pass' if all(v == 'pass' for v in verdicts) else ('fail' if 'fail' in verdicts else 'insufficient')
    return {'verdict': verdict, 'threshold': threshold, 'min_per_class_on_test': min_per_class,
            'split': '20/40/40 by sha256(trace_id)', 'modes': modes}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('labels', help='JSONL of human labels with judge verdicts (ids only)')
    ap.add_argument('--out-json')
    a = ap.parse_args(argv)
    try:
        rows = load_labels(Path(a.labels))
    except (LabelError, json.JSONDecodeError) as e:
        print(f'JUDGE_CALIBRATION_BAD_LABELS: {e}', file=sys.stderr)
        return 3
    report = evaluate_gate(rows)
    text = json.dumps(report, ensure_ascii=False, indent=2)
    if a.out_json:
        Path(a.out_json).write_text(text + '\n', encoding='utf-8')
    print(text)
    return {'pass': 0, 'fail': 1, 'insufficient': 2}[report['verdict']]


if __name__ == '__main__':
    raise SystemExit(main())
