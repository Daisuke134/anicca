"""Build an allowlisted Langfuse OTLP/HTTP JSON batch. No automatic network I/O."""
from datetime import datetime
import hashlib
import json
import re

from cost_telemetry import SURFACES, _decimal


def _identity(text):
    return hashlib.sha256(text.encode()).hexdigest()[:16]


def _attrs(values):
    return [{'key': key, 'value': {'stringValue': value}} for key, value in values.items()]


def _stamp(value):
    return str(int(datetime.fromisoformat(value).timestamp() * 1_000_000_000))


def build_otlp(receipts):
    spans, seen = [], set()
    for rec in receipts:
        if rec.get('data_class') != 'nonproduction':
            raise ValueError('nonproduction receipts only')
        tid = rec['task_id']
        if not re.fullmatch(r'[0-9a-f]{32}', tid) or tid in seen:
            raise ValueError('missing or duplicate trace id')
        seen.add(tid)
        if rec['surface'] not in SURFACES or rec['status'] not in {'success', 'failed'}:
            raise ValueError('unexpected cost dimensions')
        dims = {k: rec[k] for k in ('surface', 'prompt_version', 'judge_version', 'release_sha', 'status')}
        if any(not re.fullmatch(r'[A-Za-z0-9._-]{1,80}', v) for v in dims.values()):
            raise ValueError('unexpected cost dimension value')
        root = _identity(tid + ':task')
        common = dict(traceId=tid, startTimeUnixNano=_stamp(rec['started_at']), endTimeUnixNano=_stamp(rec['completed_at']))
        status = {'code': 1 if rec['status'] == 'success' else 2}
        spans.append(dict(common, spanId=root, name='eval-task', kind=1, status=status, attributes=_attrs({
            f'langfuse.trace.metadata.{k}': v for k, v in dims.items()})))
        for i, call in enumerate(rec['calls']):
            model = call['model']
            if not re.fullmatch(r'[A-Za-z0-9._:/-]{1,140}', model):
                raise ValueError('invalid provider model id')
            attrs = {f'langfuse.observation.metadata.{k}': v for k, v in dims.items()}
            attrs['langfuse.observation.type'] = 'generation'
            attrs['gen_ai.request.model'] = model
            usage = {k: v for k, v in call['usage'].items() if k in ('input', 'output') and type(v) is int and v >= 0}
            if usage:
                attrs['langfuse.observation.usage_details'] = json.dumps(usage)
            cost = _decimal(call['cost_usd'])
            if cost is not None:
                attrs['langfuse.observation.cost_details'] = '{"total":' + format(cost, 'f') + '}'
            attrs['langfuse.observation.metadata.cost_source'] = 'provider' if cost is not None else 'unknown'
            spans.append(dict(common, parentSpanId=root, spanId=_identity(f'{tid}:{i}'),
                              name='provider-attempt', kind=1, attributes=_attrs(attrs)))
    return {'resourceSpans': [{'scopeSpans': [{'scope': {'name': 'anicca.eval.cost'}, 'spans': spans}]}]}
