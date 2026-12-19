"""Step 4: Langfuse Live OTLP Tracing, Human Annotation Bridge & R-10/R-11/R-18 Readout.

Connects:
- R-10 (`consented_record_count.count_journal` + `export_cases.export_journal_cases`)
- R-11 (`dr_offpolicy.estimate_binary_ate`)
- R-18 (`usage_meter.summarize`)
- Self-hosted Langfuse OTLP/HTTP trace export (`/api/public/otel/v1/traces`) &
  human rubric annotation ingestion (`/api/public/scores` -> Manager API `/v1/decisions`).

Invariants:
- Allowlisted zero-PII trace attributes only (never exports raw text, psychological
  prose, emails, phones, or API keys).
- Strict synthetic-vs-real separation (`include_synthetic=False` default).
- Fail-closed score/annotation validation; honest `inconclusive` when real data
  cannot yet support R-11 causal estimation.
"""
from __future__ import annotations

import base64
import hashlib
import json
import math
from pathlib import Path
import time
import urllib.request
from typing import Any

from models.manager.api import usage_meter
from models.manager.eval.dr_offpolicy import estimate_binary_ate
from models.manager.product.consented_record_count import count_journal
from models.manager.product.export_cases import export_journal_cases

ALLOWED_ANNOTATION_SCORES = frozenset({
    'participant_benefit',
    'humor_quality',
    'restraint_quality',
    'timing_quality',
})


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
    payload: dict[str, Any],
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
    with urllib.request.urlopen(req, timeout=timeout_s) as resp:
        body = resp.read().decode('utf-8').strip()
        return json.loads(body) if body else {'http_status': resp.status}


def build_decision_otlp_batch(
    journal_path: str | Path,
    *,
    include_synthetic: bool = False,
    now: float | None = None,
) -> dict[str, Any]:
    """Build an allowlisted zero-PII Langfuse OTLP/HTTP JSON trace batch from a v2 journal."""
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
        attrs = {
            'langfuse.observation.type': 'generation',
            'langfuse.trace.metadata.surface': case.get('surface'),
            'langfuse.trace.metadata.policy_version': case.get('policy_version'),
            'langfuse.trace.metadata.backend': case.get('backend'),
            'langfuse.trace.metadata.outcome_status': case.get('outcome_status'),
            'langfuse.trace.metadata.is_synthetic': bool(case.get('is_synthetic')),
            'langfuse.observation.metadata.treatment_assigned': bool(case.get('treatment_assigned')),
            'langfuse.observation.metadata.assigned_probability': float(case.get('assigned_probability', 0.0)),
            'langfuse.observation.metadata.chosen_action_id': case.get('chosen_action_id'),
            'langfuse.observation.metadata.participant_benefit': case.get('participant_benefit'),
            'gen_ai.request.model': str(case.get('backend') or 'prior'),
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
    url = langfuse_host.rstrip('/') + '/api/public/otel/v1/traces'
    return _http_post_json(
        url,
        otlp_batch,
        headers={'Authorization': _basic_auth_header(public_key, secret_key)},
        timeout_s=timeout_s,
    )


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
    timeout_s: float = 5.0,
) -> dict[str, Any]:
    """Record a zero-PII human rubric annotation to Langfuse (/api/public/scores)
    and, for `participant_benefit`, persist a real (`is_synthetic=False`) `benefit_check`
    to live Manager API `/v1/decisions`.
    """
    if score_name not in ALLOWED_ANNOTATION_SCORES:
        raise ValueError(f'Unsupported annotation score_name: {score_name!r}')
    val = float(score_value)
    if not math.isfinite(val) or not 0.0 <= val <= 1.0:
        raise ValueError('score_value must be finite in [0.0, 1.0]')

    result: dict[str, Any] = {
        'trace_id': trace_id,
        'score_name': score_name,
        'score_value': val,
        'source': 'ANNOTATION',
        'langfuse_response': None,
        'manager_decision_response': None,
    }

    if langfuse_host:
        if not public_key or not secret_key:
            raise ValueError('public_key and secret_key required when langfuse_host is set')
        score_payload = {
            'traceId': trace_id,
            'name': score_name,
            'value': val,
            'dataType': 'NUMERIC',
            'source': 'ANNOTATION',
        }
        result['langfuse_response'] = _http_post_json(
            langfuse_host.rstrip('/') + '/api/public/scores',
            score_payload,
            headers={'Authorization': _basic_auth_header(public_key, secret_key)},
            timeout_s=timeout_s,
        )

    if score_name == 'participant_benefit':
        now_ts = time.time()
        record_id = hashlib.sha256(f'ann:{owner}:{case_id}:{now_ts}'.encode('utf-8')).hexdigest()
        result['manager_decision_response'] = _http_post_json(
            manager_base_url.rstrip('/') + '/v1/decisions',
            {
                'owner': owner,
                'record_id': record_id,
                'record': {
                    'schema_version': 'v2',
                    'case_id': case_id,
                    'delivery_id': delivery_id,
                    'event': 'benefit_check',
                    'observed_at': now_ts,
                    'benefit_score': val,
                    'is_synthetic': False,
                },
            },
            timeout_s=timeout_s,
        )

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
            'promotion_gate_ready': len(observed) >= 100,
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
        'synthetic_rows_excluded': exported['counts'].get('synthetic_rows_excluded', 0),
        'r11_causal_offpolicy': r11,
        'r18_usage_meter': r18,
        'langfuse_otlp_spans_ready': len(spans),
    }
