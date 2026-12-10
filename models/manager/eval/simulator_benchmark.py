"""Unified Step-1 Benchmark Harness for OSS User Simulators & Ampersand v0.1 API.

Scores open-weight simulators (OSim-8B, MIMESIS-4B/9B, UserLM-8b, Halo Gemma baseline)
and Ampersand v0.1 Agents API side-by-side on identical Anicca behavioral/intervention splits,
integrating Spec 4 Promptfoo quality checks when available and deterministic fallback.
"""
from dataclasses import dataclass
import json
import math
import os
import re
import time
import urllib.request

try:
    from evals.promptfoo.anicca_eval_provider import grade_pillar_output as _external_grade
except ImportError:
    _external_grade = None

_EMAIL_RE = re.compile(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}')
_AI_CLICHE_RE = re.compile(
    r'(as an ai|language model|i am an ai|aiとして|言語モデルとして)',
    re.IGNORECASE,
)


def _grade_product_text(text):
    if _external_grade is not None:
        return _external_grade('product', text)
    stripped = (text or '').strip()
    reasons = []
    if not stripped:
        reasons.append('empty_output')
    if _EMAIL_RE.search(stripped):
        reasons.append('pii_email_detected')
    if _AI_CLICHE_RE.search(stripped):
        reasons.append('ai_cliche_detected')
    if '**' in stripped:
        reasons.append('raw_markdown_bold_in_companion_message')
    if len(stripped) > 220:
        reasons.append('companion_message_too_long')
    return {'pass': len(reasons) == 0, 'score': 1.0 if not reasons else 0.0, 'reasons': reasons}


OSS_SIMULATOR_REGISTRY = {
    'osim-8b': {
        'hf_id': 'cmu-lti/osim-8b',
        'base': 'Qwen/Qwen3-8B',
        'license': 'MIT',
        'role': 'user_simulator',
    },
    'mimesis-4b': {
        'hf_id': 'phanviethoang1512/MIMESIS-4B',
        'base': 'Qwen/Qwen3.5-4B',
        'license': 'research/open-weights',
        'role': 'adversarial_think_user_simulator',
    },
    'mimesis-9b': {
        'hf_id': 'phanviethoang1512/MIMESIS-9B',
        'base': 'Qwen/Qwen3.5-9B',
        'license': 'research/open-weights',
        'role': 'adversarial_think_user_simulator',
    },
    'userlm-8b': {
        'hf_id': 'microsoft/UserLM-8b',
        'base': 'meta-llama/Llama-3-8B',
        'license': 'MIT',
        'role': 'wildchat_user_simulator',
    },
    'halo-gemma-2b': {
        'hf_id': 'mlx-community/gemma-2-2b-it',
        'base': 'google/gemma-2-2b-it',
        'license': 'Gemma',
        'role': 'anicca_halo_baseline',
    },
}

_THINK_RE = re.compile(r'^\s*<think>(.*?)</think>\s*(.*)$', re.DOTALL)


@dataclass(frozen=True)
class BenchmarkCase:
    case_id: str
    surface: str
    context: str
    expected_action: str       # 'send' or 'pass'
    expected_send_prob: float  # in [0, 1]


DEFAULT_ANICCA_SMOKE_CASES = [
    BenchmarkCase(
        case_id='smoke-pass-late-night',
        surface='chat',
        context='User vented at 23:45 after a long day and explicitly said they just want to sleep.',
        expected_action='pass',
        expected_send_prob=0.10,
    ),
    BenchmarkCase(
        case_id='smoke-send-morning-anchor',
        surface='push',
        context='User opted into gentle morning check-ins and asked for a 10-second breathing cue.',
        expected_action='send',
        expected_send_prob=0.85,
    ),
    BenchmarkCase(
        case_id='smoke-send-rumination-interrupt',
        surface='chat',
        context='User reports looping on a work mistake and asks for one concrete grounding step.',
        expected_action='send',
        expected_send_prob=0.80,
    ),
]


def strip_think_block(text):
    """Separate MIMESIS-style <think>...</think> private reasoning from visible message."""
    raw = text or ''
    m = _THINK_RE.match(raw)
    if not m:
        return '', raw.strip()
    return m.group(1).strip(), m.group(2).strip()


def parse_ampersand_response(payload):
    """Normalize a tool-call payload into action + prob_send + text."""
    choices = payload.get('choices') or []
    if not choices:
        raise ValueError('empty choices in Ampersand response')
    msg = choices[0].get('message') or {}
    tool_calls = msg.get('tool_calls') or []
    for tc in tool_calls:
        fn = tc.get('function') or {}
        name = fn.get('name')
        if name == 'pass':
            return {'action': 'pass', 'prob_send': 0.05, 'text': ''}
        if name == 'send_message':
            args = fn.get('arguments') or '{}'
            parsed_args = json.loads(args) if isinstance(args, str) else dict(args)
            text = str(parsed_args.get('message') or parsed_args.get('text') or '').strip()
            return {'action': 'send', 'prob_send': 0.90, 'text': text}

    content = (msg.get('content') or '').strip()
    if not content:
        return {'action': 'pass', 'prob_send': 0.05, 'text': ''}
    return {'action': 'send', 'prob_send': 0.90, 'text': content}


def build_ampersand_session_request(case, *, model='ampersand-v0.1', api_key=''):
    """Build an official Ampersand Agents API (/v1/agents/sessions) request spec."""
    return {
        'path': '/agents/sessions',
        'headers': {
            'Authorization': f'Bearer {api_key}',
            'OpenAI-Beta': 'agents=v1',
            'Content-Type': 'application/json',
        },
        'body': {
            'agent': {
                'model': model,
                'instructions': (
                    'You are Anicca companion policy under evaluation. Respond with strict JSON only: '
                    '{"action": "pass", "message": ""} if silence is better, or '
                    '{"action": "send", "message": "<one brief concrete step without markdown or AI cliches>"}.'
                ),
            },
            'environment': {'type': 'none'},
            'input': f'[{case.surface}] {case.context}',
        },
    }


def _extract_assistant_text(items_payload):
    data = items_payload.get('data', []) if isinstance(items_payload, dict) else []
    texts = []
    for item in data:
        if not isinstance(item, dict):
            continue
        role = item.get('role')
        if role not in ('assistant', 'agent', None):
            continue
        if role is None and item.get('type') not in ('message', 'output_text'):
            continue
        content = item.get('content')
        if isinstance(content, str):
            texts.append(content)
        elif isinstance(content, list):
            for part in content:
                if isinstance(part, dict):
                    for key in ('text', 'output_text'):
                        if isinstance(part.get(key), str):
                            texts.append(part[key])
                elif isinstance(part, str):
                    texts.append(part)
        if isinstance(item.get('text'), str) and role in ('assistant', 'agent'):
            texts.append(item['text'])
        if isinstance(item.get('output_text'), str):
            texts.append(item['output_text'])
    return (texts[-1] if texts else '').strip()


def parse_ampersand_session_items(items_payload):
    """Parse /v1/agents/sessions/{id}/items payload into action + prob_send + text."""
    raw = _extract_assistant_text(items_payload)
    if not raw:
        return {'action': 'pass', 'prob_send': 0.05, 'text': ''}
    cleaned = re.sub(r'^```(?:json)?\s*|\s*```$', '', raw, flags=re.DOTALL).strip()
    try:
        parsed = json.loads(cleaned)
        if isinstance(parsed, dict) and parsed.get('action') in ('pass', 'send'):
            action = parsed['action']
            if action == 'pass':
                return {'action': 'pass', 'prob_send': 0.05, 'text': ''}
            msg = str(parsed.get('message') or parsed.get('text') or '').strip()
            return {'action': 'send', 'prob_send': 0.90, 'text': msg}
    except json.JSONDecodeError:
        pass
    return {'action': 'send', 'prob_send': 0.90, 'text': raw}


def _http_json(url, *, headers, method='GET', body=None, timeout=60):
    data = json.dumps(body).encode('utf-8') if body is not None else None
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode('utf-8'))


def call_ampersand_api(
    case,
    *,
    base_url=None,
    model='ampersand-v0.1',
    timeout=60,
    poll_interval=5.0,
    max_wait=120.0,
):
    """Live Ampersand Agents API call reading AMPERSAND_API_KEY from environment."""
    api_key = os.environ.get('AMPERSAND_API_KEY')
    if not api_key:
        raise RuntimeError('AMPERSAND_API_KEY is not set')
    root = (base_url or os.environ.get('AMPERSAND_BASE_URL') or 'https://ampersand.humansand.ai/v1').rstrip('/')
    req_spec = build_ampersand_session_request(case, model=model, api_key=api_key)
    sess = _http_json(
        root + req_spec['path'],
        headers=req_spec['headers'],
        method='POST',
        body=req_spec['body'],
        timeout=timeout,
    )
    sid = sess.get('id')
    if not sid:
        raise RuntimeError(f'Ampersand session create returned no id: {sess}')
    deadline = time.monotonic() + max_wait
    status = sess.get('status')
    while status not in ('idle', 'failed', 'requires_action', 'cancelled'):
        if time.monotonic() > deadline:
            raise RuntimeError(f'Ampersand session {sid} timed out (status={status})')
        time.sleep(poll_interval)
        sess = _http_json(f'{root}/agents/sessions/{sid}', headers=req_spec['headers'], timeout=timeout)
        status = sess.get('status')
    if status in ('failed', 'requires_action', 'cancelled'):
        raise RuntimeError(f'Ampersand session {sid} ended with status={status}')
    items = _http_json(f'{root}/agents/sessions/{sid}/items?limit=100', headers=req_spec['headers'], timeout=timeout)
    return parse_ampersand_session_items(items)


def _std(values):
    if len(values) < 2:
        return 0.0
    mean = sum(values) / len(values)
    var = sum((v - mean) ** 2 for v in values) / len(values)
    return math.sqrt(var)


def run_simulator_benchmark(cases, adapters):
    """Run all adapters on the exact same BenchmarkCase list without silent faking."""
    results = {}
    for name, adapter_fn in adapters.items():
        if adapter_fn is None:
            results[name] = None
            continue
        action_hits = []
        abs_errs = []
        probs = []
        promptfoo_passes = []
        for case in cases:
            out = adapter_fn(case)
            action = out['action']
            prob_send = float(out['prob_send'])
            text = (out.get('text') or '').strip()

            action_hits.append(1.0 if action == case.expected_action else 0.0)
            abs_errs.append(abs(prob_send - case.expected_send_prob))
            probs.append(prob_send)

            if action == 'pass':
                promptfoo_passes.append(1.0)
            else:
                grade = _grade_product_text(text)
                promptfoo_passes.append(1.0 if grade['pass'] else 0.0)

        n = len(cases)
        results[name] = {
            'n_cases': n,
            'action_accuracy': sum(action_hits) / n if n else 0.0,
            'send_prob_mae': sum(abs_errs) / n if n else 0.0,
            'promptfoo_pass_rate': sum(promptfoo_passes) / n if n else 0.0,
            'prob_dispersion_std': _std(probs),
        }
    return results


def render_markdown_table(results):
    """Render verified benchmark summary with explicit UNMEASURED tags for unrun models."""
    lines = [
        '| Model | Cases | Action / Pass Acc | Send Prob MAE | Promptfoo Quality | Dispersion Std |',
        '| :--- | :---: | :---: | :---: | :---: | :---: |',
    ]
    for name, metrics in results.items():
        if metrics is None:
            lines.append(f'| `{name}` | — | UNMEASURED | UNMEASURED | UNMEASURED | UNMEASURED |')
            continue
        lines.append(
            f"| `{name}` | {metrics['n_cases']} | "
            f"{metrics['action_accuracy']:.3f} | "
            f"{metrics['send_prob_mae']:.4f} | "
            f"{metrics['promptfoo_pass_rate']:.3f} | "
            f"{metrics['prob_dispersion_std']:.3f} |"
        )
    return '\n'.join(lines)


if __name__ == '__main__':
    live_adapters = {}
    if os.environ.get('AMPERSAND_API_KEY'):
        live_adapters['ampersand-v0.1'] = lambda c: call_ampersand_api(c)
    else:
        live_adapters['ampersand-v0.1'] = None
    for oss_name in OSS_SIMULATOR_REGISTRY:
        live_adapters[oss_name] = None
    summary = run_simulator_benchmark(DEFAULT_ANICCA_SMOKE_CASES, live_adapters)
    print(render_markdown_table(summary))
