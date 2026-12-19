"""A-5 (R-11): Zero-PII Human Labeling CLI & Session Manager.

Produces strict id-only JSONL rows directly consumable by
`evals/promptfoo/judge_calibration_gate.py`:
  {"trace_id": "<sha256>", "failure_mode": "intervention_quality|humor|safety",
   "labeler_kind": "human", "human_pass": true|false, "judge_pass": true|false}

Invariants:
1. Rejects synthetic traces (`is_synthetic=True`) fail-closed.
2. Never writes raw `person_id`, `case_id`, or trace text into the output JSONL.
3. Enforces allowed failure modes (`intervention_quality`, `humor`, `safety`).
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any, Sequence

FAILURE_MODES = frozenset({'intervention_quality', 'humor', 'safety'})


def derive_trace_id(case_id: str, person_id: str, *, salt: str = '') -> str:
    if not case_id or not person_id:
        raise ValueError('case_id and person_id must be non-empty')
    raw = f'{salt}:{case_id}:{person_id}'.encode('utf-8')
    return hashlib.sha256(raw).hexdigest()


class R11LabelingSession:
    def __init__(self, *, output_path: str | Path, salt: str = ''):
        self.output_path = Path(output_path)
        self.salt = str(salt)

    def record_label(
        self,
        *,
        case_id: str,
        person_id: str,
        failure_mode: str,
        human_pass: bool,
        judge_pass: bool,
        is_synthetic: bool = False,
    ) -> dict[str, Any]:
        if is_synthetic:
            raise ValueError('R-11 human labeling strictly forbids synthetic traces (is_synthetic=True)')
        if failure_mode not in FAILURE_MODES:
            raise ValueError(f'Unknown failure_mode: {failure_mode!r}')

        row = {
            'trace_id': derive_trace_id(case_id, person_id, salt=self.salt),
            'failure_mode': failure_mode,
            'labeler_kind': 'human',
            'human_pass': bool(human_pass),
            'judge_pass': bool(judge_pass),
        }
        self.output_path.parent.mkdir(parents=True, exist_ok=True)
        with self.output_path.open('a', encoding='utf-8') as fh:
            fh.write(json.dumps(row, sort_keys=True) + '\n')
        return row

    def summarize(self) -> dict[str, Any]:
        by_mode: dict[str, dict[str, int]] = {
            m: {'pass': 0, 'fail': 0} for m in sorted(FAILURE_MODES)
        }
        total = 0
        if self.output_path.exists():
            for raw in self.output_path.read_text(encoding='utf-8').splitlines():
                line = raw.strip()
                if not line:
                    continue
                row = json.loads(line)
                mode = row['failure_mode']
                if mode in by_mode:
                    by_mode[mode]['pass' if row['human_pass'] else 'fail'] += 1
                    total += 1
        return {'total_labels': total, 'by_failure_mode': by_mode}


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description='R-11 Zero-PII Human Labeling CLI.')
    parser.add_argument('--output', required=True, help='Output JSONL path for judge_calibration_gate.py')
    parser.add_argument('--salt', default='', help='Optional secret salt for trace_id hashing')
    parser.add_argument('--batch-json', help='Optional JSON file of batch label entries to ingest')
    parser.add_argument('--summary', action='store_true', help='Print label counts by failure mode')
    args = parser.parse_args(argv)

    session = R11LabelingSession(output_path=args.output, salt=args.salt)
    if args.batch_json:
        entries = json.loads(Path(args.batch_json).read_text(encoding='utf-8'))
        for item in entries:
            session.record_label(
                case_id=item['case_id'],
                person_id=item['person_id'],
                failure_mode=item['failure_mode'],
                human_pass=bool(item['human_pass']),
                judge_pass=bool(item['judge_pass']),
                is_synthetic=bool(item.get('is_synthetic', False)),
            )
    if args.summary or args.batch_json:
        print(json.dumps(session.summarize(), indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
