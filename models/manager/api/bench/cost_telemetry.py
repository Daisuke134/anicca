"""Non-production eval costs. No prompts, outputs, users or headers in records."""
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
import json
import os
from pathlib import Path
import re
from uuid import uuid4

SURFACES = {'managerbench', 'comedy', 'agent-loop', 'society'}


def _decimal(value):
    try:
        d = Decimal(str(value))
        return d if d.is_finite() and d >= 0 else None
    except (InvalidOperation, ValueError):
        return None


def capture_usage(response):
    usage = response.get('usage') if isinstance(response, dict) else None
    usage = usage if isinstance(usage, dict) else {}
    tokens = {dst: usage[src] for src, dst in (('prompt_tokens', 'input'), ('completion_tokens', 'output'))
              if type(usage.get(src)) is int and usage[src] >= 0}
    cost = _decimal(usage.get('cost'))
    return tokens, cost


class TaskCost:
    def __init__(self, surface, prompt_version, judge_version='none'):
        if surface not in SURFACES or not all(re.fullmatch(r'[a-zA-Z0-9._-]{1,80}', v) for v in (prompt_version, judge_version)):
            raise ValueError('invalid static cost tags')
        sha = os.environ.get('EVAL_COST_RELEASE_SHA', '')
        self.meta = dict(surface=surface, prompt_version=prompt_version, judge_version=judge_version,
                         release_sha=sha if re.fullmatch(r'[0-9a-f]{40}', sha) else 'unknown')
        self.task_id = uuid4().hex
        self.started_at = datetime.now(timezone.utc).isoformat()
        self.calls = []

    def record(self, model, response=None):
        if not re.fullmatch(r'[a-zA-Z0-9._:/-]{1,140}', model):
            model = 'unidentified-model'
        usage, cost = capture_usage(response)
        self.calls.append(dict(model=model, usage=usage, cost_usd=str(cost) if cost is not None else None))

    def finish(self, passed):
        # The legacy runners write locally only; no implicit SDK exporter or capture.
        path = os.environ.get('EVAL_COST_LEDGER')
        if not path or os.environ.get('EVAL_COST_DATA_CLASS') != 'nonproduction':
            return
        dec = dict(self.meta, task_id=self.task_id, status='success' if passed else 'failed',
                   data_class="nonproduction", started_at=self.started_at, completed_at=datetime.now(timezone.utc).isoformat(), calls=self.calls)
        fd = os.open(Path(path), os.O_APPEND | os.O_CREAT | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
        try:
            os.write(fd, (json.dumps(dec, separators=(',', ':')) + '\n').encode())
        finally:
            os.close(fd)


def weekly_summary(records):
    """UTC Monday weeks; keep known spend separate from unavailable totals."""
    out, seen = {}, set()
    for rec in records:
        if rec['task_id'] in seen:
            raise ValueError('duplicate task receipt')
        seen.add(rec['task_id'])
        day = datetime.fromisoformat(rec['completed_at']).astimezone(timezone.utc).date()
        key = ((day - timedelta(days=day.weekday())).isoformat(), rec['surface'], rec['status'])
        bucket = out.setdefault(key, dict(tasks=0, calls=0, unknown_calls=0, zero_call_tasks=0, known_usd=Decimal(0)))
        bucket['tasks'] += 1
        bucket['zero_call_tasks'] += not bool(rec['calls'])
        for call in rec['calls']:
            cost = _decimal(call['cost_usd'])
            bucket['calls'] += 1
            if cost is None:
                bucket['unknown_calls'] += 1
            else:
                bucket['known_usd'] += cost
    for bucket in out.values():
        bucket['usd_per_task'] = (None if bucket['unknown_calls'] or bucket['zero_call_tasks']
                                  else str(bucket['known_usd'] / bucket['tasks']))
        bucket['known_usd'] = str(bucket['known_usd'])
    return out
