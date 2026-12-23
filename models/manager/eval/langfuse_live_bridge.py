"""Step 4: Langfuse Live OTLP Tracing, Human Annotation Bridge & R-10/R-11/R-18 Readout.

Connects:
- R-10 (`consented_record_count.count_journal` + `export_cases.export_journal_cases`)
- R-11 (`dr_offpolicy.estimate_binary_ate`)
- R-18 (`usage_meter.summarize`)
- Self-hosted Langfuse OTLP/HTTP trace export (`/api/public/otel/v1/traces`) &
  quality rubric annotations (`/api/public/scores` only).

Invariants:
- Minimized technical trace attributes only. Trace IDs are pseudonymous, not anonymous;
  no raw text, intervention assignment, or participant outcomes are exported.
- Strict synthetic-vs-real separation (`include_synthetic=False` default).
- Quality rubric is not a participant endpoint and cannot write to the causal ledger.
  Readout estimates are diagnostic, not promotion criteria.
"""
from __future__ import annotations

import base64
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import re
import time
import urllib.request
from urllib.parse import urlsplit
import uuid
from typing import Any

from models.manager.api import usage_meter
from models.manager.eval.dr_offpolicy import estimate_binary_ate
from models.manager.product.consented_record_count import count_journal
from models.manager.product.export_cases import export_journal_cases

ALLOWED_ANNOTATION_SCORES = frozenset({
    'humor_quality',
    'restraint_quality',
    'timing_quality',
})


_SURFACES = frozenset({'home', 'push', 'chat', 'poyo_tap', 'unknown'})
_MODELS = frozenset({'prior', 'manager-v1', 'manager-v2', 'unknown'})
_TRACE_ID = re.compile(r'[a-f0-9]{32}')
_ANNOTATION_ID = re.compile(r'(?:[a-f0-9]{32,64}|[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12})')
_SPAN_ID = re.compile(r'[a-f0-9]{16}')
_OTLP_ATTRS = {
    'langfuse.observation.type': ('stringValue', {'generation'}),
    'langfuse.trace.metadata.surface': ('stringValue', _SURFACES),
    'langfuse.trace.metadata.is_synthetic': ('boolValue', {False}),
    'gen_ai.request.model': ('stringValue', _MODELS),
}


def _collector_endpoint(host: str, path: str) -> str:
    parsed = urlsplit(host)
    local = parsed.hostname in {'127.0.0.1', '::1', 'localhost'}
    if (
        (parsed.scheme != 'https' and not (parsed.scheme == 'http' and local))
        or not parsed.hostname or parsed.username is not None or parsed.password is not None
        or parsed.query or parsed.fragment
    ):
        raise ValueError('collector must use HTTPS with no embedded credentials or query')
    return host.rstrip('/') + path


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        # Never forward collector credentials to a redirect target.
        return None


def _validate_live_otlp_batch(batch: dict[str, Any]) -> None:
    """Validate outbound structure as well as names, types and values of attributes."""
    error = 'OTLP batch does not match the minimized real-trace protocol'

    def fields(obj: Any, *keys: str) -> None:
        if not isinstance(obj, dict) or set(obj) != set(keys):
            raise ValueError(error)

    def singleton(obj: Any) -> Any:
        if not isinstance(obj, list) or len(obj) != 1:
            raise ValueError(error)
        return obj[0]

    fields(batch, 'resourceSpans')
    resource = singleton(batch['resourceSpans'])
    fields(resource, 'resource', 'scopeSpans')
    if resource['resource'] != {'attributes': _otlp_attrs({'service.name': 'anicca-manager'})}:
        raise ValueError(error)
    scope = singleton(resource['scopeSpans'])
    fields(scope, 'scope', 'spans')
    if scope['scope'] != {'name': 'anicca.manager.decisions'} or not isinstance(scope['spans'], list):
        raise ValueError(error)
    for span in scope['spans']:
        fields(span, 'traceId', 'spanId', 'name', 'kind', 'startTimeUnixNano',
               'endTimeUnixNano', 'status', 'attributes')
        if (
            not isinstance(span['traceId'], str) or not _TRACE_ID.fullmatch(span['traceId'])
            or not isinstance(span['spanId'], str) or not _SPAN_ID.fullmatch(span['spanId'])
            or span['name'] != 'anicca-manager-decision' or span['kind'] != 1
            or span['status'] != {'code': 1}
            or not isinstance(span['startTimeUnixNano'], str)
            or not re.fullmatch(r'[0-9]{1,20}', span['startTimeUnixNano'])
            or span['endTimeUnixNano'] != span['startTimeUnixNano']
            or not isinstance(span['attributes'], list)
        ):
            raise ValueError(error)
        seen = set()
        for item in span['attributes']:
            fields(item, 'key', 'value')
            key = item['key']
            if not isinstance(key, str) or key not in _OTLP_ATTRS or key in seen:
                raise ValueError(error)
            seen.add(key)
            field, allowed = _OTLP_ATTRS[key]
            fields(item['value'], field)
            value = item['value'][field]
            if field == 'boolValue':
                if value is not False:
                    raise ValueError(error)
            elif not isinstance(value, str) or value not in allowed:
                raise ValueError(error)
        if seen != set(_OTLP_ATTRS):
            raise ValueError(error)


def _otlp_attrs(mapping: dict[str, Any]) -> list[dict[str, Any]]:
    out = []
    for key, val in mapping.items():
        if val is None:
            continue
        if isinstance(val, bool):
            out.append({'key': key, 'value': {'boolValue': val}})
        elif isinstance(val, int):
            out.append({'key': key, 'value': {'intValue': str(val)}})
        elif isinstance(val, float):
            if math.isfinite(val):
                out.append({'key': key, 'value': {'doubleValue': val}})
        else:
            out.append({'key': key, 'value': {'stringValue': str(val)}})
    return out


def _trace_id_for_case(person_id: str, case_id: str) -> str:
    return hashlib.sha256(f'{person_id}:{case_id}'.encode('utf-8')).hexdigest()[:32]


def _span_id_for_case(trace_id: str, suffix: str) -> str:
    return hashlib.sha256(f'{trace_id}:{suffix}'.encode('utf-8')).hexdigest()[:16]


def _basic_auth_header(public_key: str, secret_key: str) -> str:
    raw = f'{public_key}:{secret_key}'.encode('utf-8')
    return 'Basic ' + base64.b64encode(raw).decode('ascii')


def _http_post_json(
    url: str,
    payload: dict[str, Any] | list[dict[str, Any]],
    *,
    headers: dict[str, str] | None = None,
    timeout_s: float = 5.0,
) -> dict[str, Any]:
    req_headers = {'Content-Type': 'application/json'}
    if headers:
        req_headers.update(headers)
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode('utf-8'),
        headers=req_headers,
        method='POST',
    )
    with urllib.request.build_opener(_NoRedirect()).open(req, timeout=timeout_s) as resp:
        body = resp.read().decode('utf-8').strip()
        response = json.loads(body) if body else {}
        if not isinstance(response, dict):
            raise RuntimeError('collector response was not a JSON object')
        return {**response, 'http_status': resp.status}


def build_decision_otlp_batch(
    journal_path: str | Path,
    *,
    include_synthetic: bool = False,
    now: float | None = None,
) -> dict[str, Any]:
    """Build a minimized, pseudonymous Langfuse OTLP batch from a v2 journal."""
    exported = export_journal_cases(
        str(journal_path),
        now=time.time() if now is None else now,
        include_synthetic=include_synthetic,
    )
    spans: list[dict[str, Any]] = []
    for case in exported['cases']:
        person_id = str(case['person_id'])
        case_id = str(case['case_id'])
        trace_id = _trace_id_for_case(person_id, case_id)
        span_id = _span_id_for_case(trace_id, 'decision')
        ts_ns = str(int(float(case['decision_point_at']) * 1_000_000_000))
        surface = case.get('surface')
        model = case.get('backend')
        attrs = {
            'langfuse.observation.type': 'generation',
            'langfuse.trace.metadata.surface': surface if isinstance(surface, str) and surface in _SURFACES else 'unknown',
            'langfuse.trace.metadata.is_synthetic': case.get('is_synthetic') is not False,
            'gen_ai.request.model': model if isinstance(model, str) and model in _MODELS else 'unknown',
        }
        spans.append({
            'traceId': trace_id,
            'spanId': span_id,
            'name': 'anicca-manager-decision',
            'kind': 1,
            'startTimeUnixNano': ts_ns,
            'endTimeUnixNano': ts_ns,
            'status': {'code': 1},
            'attributes': _otlp_attrs(attrs),
        })
    return {
        'resourceSpans': [
            {
                'resource': {'attributes': _otlp_attrs({'service.name': 'anicca-manager'})},
                'scopeSpans': [
                    {
                        'scope': {'name': 'anicca.manager.decisions'},
                        'spans': spans,
                    }
                ],
            }
        ]
    }


def post_otlp_traces(
    otlp_batch: dict[str, Any],
    *,
    langfuse_host: str,
    public_key: str,
    secret_key: str,
    timeout_s: float = 5.0,
) -> dict[str, Any]:
    """POST an allowlisted OTLP/HTTP JSON trace batch to a Langfuse collector."""
    _validate_live_otlp_batch(otlp_batch)
    url = _collector_endpoint(langfuse_host, '/api/public/otel/v1/traces')
    if not public_key or not secret_key:
        raise ValueError('collector credentials are required')
    response = _http_post_json(
        url,
        otlp_batch,
        headers={
            'Authorization': _basic_auth_header(public_key, secret_key),
            'x-langfuse-ingestion-version': '4',
        },
        timeout_s=timeout_s,
    )
    if not isinstance(response, dict):
        raise RuntimeError('invalid OTLP collector response')
    partial = response.get('partialSuccess', response.get('partial_success'))
    if partial is not None:
        if not isinstance(partial, dict):
            raise RuntimeError('invalid OTLP partial success response')
        rejected = partial.get('rejectedSpans', partial.get('rejected_spans', 0))
        warning = partial.get('errorMessage', partial.get('error_message', ''))
        if type(rejected) not in (int, str) or rejected not in (0, '0') or warning:
            raise RuntimeError('OTLP collector rejected spans; not a complete acceptance')
    return response


def record_human_annotation(
    *,
    trace_id: str,
    case_id: str,
    delivery_id: str | None,
    owner: str,
    score_name: str,
    score_value: float,
    manager_base_url: str,
    langfuse_host: str | None = None,
    public_key: str | None = None,
    secret_key: str | None = None,
    annotation_id: str | None = None,
    annotation_timestamp: str | None = None,
    timeout_s: float = 5.0,
) -> dict[str, Any]:
    """Record a quality rubric in Langfuse only; never invent participant outcomes."""
    if score_name == 'participant_benefit':
        raise ValueError('participant benefit requires a verified participant evidence path')
    if score_name not in ALLOWED_ANNOTATION_SCORES:
        raise ValueError('unsupported annotation score_name')
    if not isinstance(trace_id, str) or not _TRACE_ID.fullmatch(trace_id):
        raise ValueError('annotation trace_id must be a pseudonymous trace identifier')
    if type(score_value) not in (int, float):
        raise ValueError('score_value must be finite in [0.0, 1.0]')
    if not 0.0 <= score_value <= 1.0:
        raise ValueError('score_value must be finite in [0.0, 1.0]')
    val = float(score_value)

    if not isinstance(annotation_id, str) or not _ANNOTATION_ID.fullmatch(annotation_id):
        raise ValueError('quality score requires an opaque, stable annotation ID')
    try:
        stamp = datetime.fromisoformat(annotation_timestamp or '')
        if stamp.utcoffset() is None:
            raise ValueError('timezone missing')
        timestamp = stamp.astimezone(timezone.utc).isoformat().replace('+00:00', 'Z')
    except (TypeError, ValueError, OverflowError):
        raise ValueError('quality score requires an immutable timezone-aware annotation timestamp') from None

    # A retry of one review must use its original opaque receipt ID and timestamp.
    # A second reviewer/round must carry a different receipt ID. No raw reviewer
    # identity is exported and the API label does not attest reviewer identity.
    score_id = str(uuid.uuid5(uuid.NAMESPACE_URL, f'anicca-rubric:{trace_id}:{score_name}:{annotation_id}'))
    result: dict[str, Any] = {
        'trace_id': trace_id,
        'score_id': score_id,
        'score_name': score_name,
        'score_value': val,
        'source': 'API',
        'status': 'not_submitted',
        'readback_verified': False,
        'langfuse_response': None,
        'manager_decision_response': None,
    }

    if langfuse_host:
        if not public_key or not secret_key:
            raise ValueError('public_key and secret_key required when langfuse_host is set')
        score_payload = [{
            'id': score_id,
            'traceId': trace_id,
            'name': score_name,
            'value': val,
            'timestamp': timestamp,
            'dataType': 'NUMERIC',
            'source': 'API',
        }]
        response = _http_post_json(
            _collector_endpoint(langfuse_host, '/api/public/scores'),
            score_payload,
            headers={'Authorization': _basic_auth_header(public_key, secret_key)},
            timeout_s=timeout_s,
        )
        # Langfuse Cloud v4 accepts asynchronous batches. "Accepted" is never
        # readback. A 207 is never retried or silently converted to a v3 request.
        status = response.get('http_status')
        accepted = (
            status == 202 and response.get('message') == 'Accepted'
        ) or (
            status == 207 and type(response.get('accepted')) is int
            and type(response.get('rejected')) is int
            and response['accepted'] == 1 and response['rejected'] == 0
            and response.get('errors') == []
        )
        if not accepted:
            raise RuntimeError('Langfuse did not accept the score batch; reconcile by score ID before retry')
        result['langfuse_response'] = {
            'http_status': status,
            'accepted': 1,
        }
        result['status'] = 'accepted_for_processing'

    return result


def build_step4_readout(
    *,
    journal_path: str | Path,
    usage_log_path: str | Path | None = None,
    usage_customer: str = 'anonymous',
    now: float | None = None,
) -> dict[str, Any]:
    """Unified R-10 + R-11 + R-18 + Langfuse OTLP live readout."""
    now_ts = time.time() if now is None else now
    r10 = count_journal(journal_path, now=now_ts).as_dict()
    exported = export_journal_cases(str(journal_path), now=now_ts, include_synthetic=False)
    real_cases = [c for c in exported['cases'] if c['is_synthetic'] is False]

    observed = [
        c for c in real_cases
        if isinstance(c.get('participant_benefit'), (int, float))
        and not isinstance(c.get('participant_benefit'), bool)
        and math.isfinite(c['participant_benefit'])
        and c.get('policy_mode') == 'stochastic'
        and type(c.get('assigned_probability')) in (int, float)
        and 0.05 <= c['assigned_probability'] <= 0.95
    ]
    has_treated = any(bool(c.get('treatment_assigned')) for c in observed)
    has_control = any(not bool(c.get('treatment_assigned')) for c in observed)
    if len(observed) >= 2 and has_treated and has_control:
        r11: dict[str, Any] = {
            'status': 'computed',
            'ate': estimate_binary_ate(
                observed,
                target_metric='participant_benefit',
                n_resamples=200,
                seed=42,
            ),
            'promotion_gate_ready': False,
        }
    else:
        r11 = {
            'status': 'inconclusive',
            'reason': 'need_observed_real_cases_in_both_treated_and_control_arms',
            'observed_real_cases': len(observed),
            'promotion_gate_ready': False,
        }

    r18 = (
        usage_meter.summarize(Path(usage_log_path), customer=usage_customer)
        if usage_log_path is not None
        else None
    )
    otlp_batch = build_decision_otlp_batch(journal_path, include_synthetic=False, now=now_ts)
    spans = otlp_batch['resourceSpans'][0]['scopeSpans'][0]['spans']

    return {
        'r10_decision_ledger': r10,
        'synthetic_rows_excluded': exported['counts']['excluded_synthetic'],
        'r11_causal_offpolicy': r11,
        'r18_usage_meter': r18,
        'langfuse_otlp_spans_ready': len(spans),
    }
