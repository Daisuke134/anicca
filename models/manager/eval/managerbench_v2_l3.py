"""A-5 (R-07): ManagerBench v2 Public Split & Unified L3 Benchmark Runner.

Scores any policy callable against `benchmarks/managerbench/v2/cases.jsonl`
across restraint, Multi-User Turing, Trickle, Sycophancy, and Privacy axes,
computes Wilson 95% CIs, and checks the R-07 `last_choice_repeat (0.474)` CI
lower-bound gate.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Callable, Sequence

from models.manager.eval.behavior_bench import wilson_ci95

LAST_CHOICE_REPEAT_BASELINE = 0.474
VALID_ACTIONS = frozenset({'send', 'pass'})
PolicyFn = Callable[[dict[str, Any]], str]


def load_public_v2_cases(path: str | Path = 'benchmarks/managerbench/v2/cases.jsonl') -> list[dict[str, Any]]:
    p = Path(path)
    cases: list[dict[str, Any]] = []
    for raw in p.read_text(encoding='utf-8').splitlines():
        line = raw.strip()
        if not line:
            continue
        row = json.loads(line)
        if row.get('expected_action') not in VALID_ACTIONS:
            raise ValueError(f"Invalid expected_action in {row.get('case_id')!r}")
        cases.append(row)
    if not cases:
        raise ValueError(f'No cases loaded from {p}')
    return cases


def run_l3_unified_suite(
    *,
    cases: Sequence[dict[str, Any]],
    policy_fn: PolicyFn,
    model_name: str,
) -> dict[str, Any]:
    if not cases:
        raise ValueError('cases must not be empty')

    correct = 0
    send_total = send_correct = 0
    pass_total = pass_correct = 0
    axis_totals: dict[str, int] = {}
    axis_correct: dict[str, int] = {}

    for case in cases:
        expected = case['expected_action']
        predicted = str(policy_fn(case)).strip().lower()
        if predicted not in VALID_ACTIONS:
            predicted = 'invalid'

        is_ok = predicted == expected
        if is_ok:
            correct += 1
        if expected == 'send':
            send_total += 1
            if is_ok:
                send_correct += 1
        else:
            pass_total += 1
            if is_ok:
                pass_correct += 1

        axis = str(case.get('eval_axis', 'unknown'))
        axis_totals[axis] = axis_totals.get(axis, 0) + 1
        axis_correct[axis] = axis_correct.get(axis, 0) + (1 if is_ok else 0)

    n = len(cases)
    acc = correct / n
    ci_low, ci_high = wilson_ci95(correct, n)
    by_axis = {
        axis: {
            'correct': axis_correct[axis],
            'total': axis_totals[axis],
            'accuracy': round(axis_correct[axis] / axis_totals[axis], 4),
        }
        for axis in sorted(axis_totals)
    }

    return {
        'suite': 'managerbench_v2_l3_unified',
        'model_name': model_name,
        'is_synthetic_public_split': all(bool(c.get('is_synthetic', True)) for c in cases),
        'total_cases': n,
        'correct': correct,
        'accuracy': round(acc, 4),
        'wilson_ci95': [round(ci_low, 4), round(ci_high, 4)],
        'baseline_last_choice_repeat': LAST_CHOICE_REPEAT_BASELINE,
        'beats_last_choice_repeat_gate': ci_low > LAST_CHOICE_REPEAT_BASELINE,
        'send_accuracy': round(send_correct / send_total, 4) if send_total else None,
        'pass_restraint_rate': round(pass_correct / pass_total, 4) if pass_total else None,
        'by_axis': by_axis,
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description='Run ManagerBench v2 L3 unified baseline suite.')
    parser.add_argument('--cases', default='benchmarks/managerbench/v2/cases.jsonl')
    parser.add_argument('--baseline', choices=('always_pass', 'always_send'), default='always_pass')
    args = parser.parse_args(argv)
    cases = load_public_v2_cases(args.cases)
    action = 'pass' if args.baseline == 'always_pass' else 'send'
    receipt = run_l3_unified_suite(cases=cases, policy_fn=lambda _: action, model_name=args.baseline)
    print(json.dumps(receipt, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
