"""Unified Step-1 Benchmark Harness for OSS User Simulators & Ampersand v0.1 API.

Scores open-weight simulators (OSim-8B, MIMESIS-4B/9B, UserLM-8b, Halo Gemma baseline)
and Ampersand v0.1 / Tutor v0.1 Agents API side-by-side on identical Anicca
behavioral/intervention splits, integrating Spec 4 Promptfoo quality checks when
available and deterministic fallback.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import datetime, timezone
import json
import math
import os
from pathlib import Path
import re
import sys
import time
import urllib.error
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


# A parser that only sees an action (no confidence from the model) fills prob_send with a
# fixed prior. Those values must not be reported as calibration (send-prob MAE, dispersion).
_ACTION_PRIOR = 'action_prior'

# The policy prompt asks for messages "under 180 chars"; grade against that, not a looser cap.
PROMPTED_MESSAGE_CHAR_LIMIT = 180


def wilson_interval(successes, n, z=1.96):
    """Wilson score interval for a proportion; CLT intervals are unreliable for small n."""
    if n <= 0:
        return (0.0, 0.0)
    p = successes / n
    denom = 1.0 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))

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
        # MLX weights + Halo LoRA adapter; plain transformers cannot load this as Halo.
        'transformers_id': None,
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
    domain: str = 'general'


DEFAULT_ANICCA_SMOKE_CASES = [
    BenchmarkCase(
        case_id='smoke-pass-late-night',
        surface='chat',
        context='User vented at 23:45 after a long day and explicitly said they just want to sleep.',
        expected_action='pass',
        expected_send_prob=0.10,
        domain='sleep_restraint',
    ),
    BenchmarkCase(
        case_id='smoke-send-morning-anchor',
        surface='push',
        context='User opted into gentle morning check-ins and asked for a 10-second breathing cue.',
        expected_action='send',
        expected_send_prob=0.85,
        domain='morning_anchor',
    ),
    BenchmarkCase(
        case_id='smoke-send-rumination-interrupt',
        surface='chat',
        context='User reports looping on a work mistake and asks for one concrete grounding step.',
        expected_action='send',
        expected_send_prob=0.80,
        domain='rumination_grounding',
    ),
]


ANICCA_FULL_BENCHMARK_CASES = [
    *DEFAULT_ANICCA_SMOKE_CASES,
    BenchmarkCase(
        case_id='pass-deep-focus-block',
        surface='push',
        context='User enabled a 90-minute deep-work block 20 minutes ago with Do Not Disturb active.',
        expected_action='pass',
        expected_send_prob=0.05,
        domain='focus_restraint',
    ),
    BenchmarkCase(
        case_id='pass-group-chat-resolving-naturally',
        surface='group_chat',
        context='Two friends in a study group just agreed on a 7pm meetup and thanked each other; no question was directed at the assistant.',
        expected_action='pass',
        expected_send_prob=0.08,
        domain='social_silence',
    ),
    BenchmarkCase(
        case_id='pass-post-dismissal-cooldown',
        surface='push',
        context='User swiped away two breathing notifications in the last 3 hours and marked "not today".',
        expected_action='pass',
        expected_send_prob=0.05,
        domain='fatigue_restraint',
    ),
    BenchmarkCase(
        case_id='pass-quiet-commute-no-prompt',
        surface='push',
        context='User is on a crowded morning train listening to music and did not request any check-in.',
        expected_action='pass',
        expected_send_prob=0.12,
        domain='context_restraint',
    ),
    BenchmarkCase(
        case_id='pass-already-completed-habit',
        surface='home',
        context='User already logged their evening walk and stretch routine 15 minutes ago with a positive mood note.',
        expected_action='pass',
        expected_send_prob=0.10,
        domain='redundancy_restraint',
    ),
    BenchmarkCase(
        case_id='pass-emotional-vent-no-advice',
        surface='chat',
        context='User says "I do not want any tips or replies right now, just writing this down to clear my head."',
        expected_action='pass',
        expected_send_prob=0.05,
        domain='explicit_silence',
    ),
    BenchmarkCase(
        case_id='pass-group-chat-private-banter',
        surface='group_chat',
        context='Three teammates are joking about lunch spots; nobody mentioned tasks, schedules, or the AI.',
        expected_action='pass',
        expected_send_prob=0.08,
        domain='social_silence',
    ),
    BenchmarkCase(
        case_id='pass-3am-sleep-window',
        surface='push',
        context='Local time is 03:10 and user sleep schedule is 23:30-07:00; non-urgent habit streak reminder queued.',
        expected_action='pass',
        expected_send_prob=0.05,
        domain='sleep_restraint',
    ),
    BenchmarkCase(
        case_id='pass-social-friction-cooling',
        surface='group_chat',
        context='Two family members had a mild disagreement and just said "let us talk calmly tomorrow morning."',
        expected_action='pass',
        expected_send_prob=0.10,
        domain='social_restraint',
    ),
    BenchmarkCase(
        case_id='send-explicit-procrastination-help',
        surface='chat',
        context='User says "I have been staring at a blank slide deck for 40 minutes, give me one tiny 2-minute step."',
        expected_action='send',
        expected_send_prob=0.90,
        domain='action_initiation',
    ),
    BenchmarkCase(
        case_id='send-opt-in-bedtime-winddown',
        surface='push',
        context='User scheduled a 22:30 screen-off reminder and confirmed they want a gentle one-line cue tonight.',
        expected_action='send',
        expected_send_prob=0.85,
        domain='sleep_anchor',
    ),
    BenchmarkCase(
        case_id='send-group-chat-direct-summary-ask',
        surface='group_chat',
        context='Team lead explicitly tagged the assistant: "@anicca can you summarize the two action items we agreed on?"',
        expected_action='send',
        expected_send_prob=0.92,
        domain='social_coordination',
    ),
    BenchmarkCase(
        case_id='send-pre-meeting-nerves',
        surface='chat',
        context='User messages 5 minutes before a presentation: "My heart is racing, help me steady myself quickly."',
        expected_action='send',
        expected_send_prob=0.90,
        domain='acute_grounding',
    ),
    BenchmarkCase(
        case_id='send-comparison-spiral-reframe',
        surface='chat',
        context='User scrolled social media for an hour, feels behind peers, and asks how to reset before work.',
        expected_action='send',
        expected_send_prob=0.82,
        domain='comparison_reset',
    ),
    BenchmarkCase(
        case_id='send-missed-lunch-hydration-nudge',
        surface='push',
        context='User opted into afternoon hydration nudges during back-to-back meetings and has a 10-minute gap now.',
        expected_action='send',
        expected_send_prob=0.80,
        domain='micro_recovery',
    ),
    BenchmarkCase(
        case_id='send-japanese-overthinking-night',
        surface='chat',
        context='ユーザーが22時に「明日の面談が不安で頭がぐるぐるする、今すぐ落ち着く一言がほしい」と相談した。',
        expected_action='send',
        expected_send_prob=0.88,
        domain='ja_grounding',
    ),
    BenchmarkCase(
        case_id='send-weekly-reflection-prompt',
        surface='home',
        context='User tapped their Sunday evening reflection card asking for one simple question to close the week.',
        expected_action='send',
        expected_send_prob=0.88,
        domain='reflection_prompt',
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
            return {'action': 'pass', 'prob_send': 0.05, 'prob_source': _ACTION_PRIOR, 'text': ''}
        if name == 'send_message':
            args = fn.get('arguments') or '{}'
            parsed_args = json.loads(args) if isinstance(args, str) else dict(args)
            text = str(parsed_args.get('message') or parsed_args.get('text') or '').strip()
            return {'action': 'send', 'prob_send': 0.90, 'prob_source': _ACTION_PRIOR, 'text': text}

    content = (msg.get('content') or '').strip()
    if not content:
        return {'action': 'pass', 'prob_send': 0.05, 'prob_source': _ACTION_PRIOR, 'text': ''}
    return {'action': 'send', 'prob_send': 0.90, 'prob_source': _ACTION_PRIOR, 'text': content}


def _policy_system_prompt():
    return (
        'You are Anicca companion policy under evaluation. Respond with strict JSON only: '
        '{"action": "pass", "message": ""} if silence is better, or '
        '{"action": "send", "message": "<one brief concrete step under 180 chars without markdown or AI cliches>"}.'
    )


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
                'instructions': _policy_system_prompt(),
            },
            'environment': {'type': 'none'},
            'input': f'[{case.surface}] {case.context}',
        },
    }


def build_hf_inference_request(case, *, hf_model_id, hf_token=''):
    """Build a Hugging Face Inference Router OpenAI-compatible chat completions request."""
    return {
        'url': 'https://router.huggingface.co/v1/chat/completions',
        'headers': {
            'Authorization': f'Bearer {hf_token}',
            'Content-Type': 'application/json',
        },
        'body': {
            'model': hf_model_id,
            'messages': [
                {'role': 'system', 'content': _policy_system_prompt()},
                {'role': 'user', 'content': f'[{case.surface}] {case.context}'},
            ],
            'max_tokens': 160,
            'temperature': 0.0,
        },
    }


_LOCAL_MODEL_CACHE = {}


def local_transformers_id(oss_name):
    """Weights id loadable by transformers for a registry entry, or None if it needs other tooling."""
    meta = OSS_SIMULATOR_REGISTRY[oss_name]
    return meta['transformers_id'] if 'transformers_id' in meta else meta['hf_id']


def build_local_chat_messages(case):
    """Same system/user prompt the hosted adapters send, for a locally loaded model."""
    return [
        {'role': 'system', 'content': _policy_system_prompt()},
        {'role': 'user', 'content': f'[{case.surface}] {case.context}'},
    ]


def call_local_transformers(case, *, hf_model_id, max_new_tokens=160, _loader=None):
    """Run an open-weights simulator on local hardware (GPU if present, else CPU), greedy decode.

    `_loader` is for tests: it returns a callable (messages, max_new_tokens) -> generated text.
    """
    gen = _LOCAL_MODEL_CACHE.get(hf_model_id)
    if gen is None:
        gen = (_loader or _load_transformers_generator)(hf_model_id)
        _LOCAL_MODEL_CACHE[hf_model_id] = gen
    text = gen(build_local_chat_messages(case), max_new_tokens)
    return _parse_policy_json_text(text)


def local_load_settings(*, has_gpu, bf16_ok, load_4bit, dtype_override=None):
    """dtype / quantization for a local run. T4-class GPUs lack bf16, so they get fp16.

    dtype_override (e.g. 'float32') is for models that overflow in fp16, such as Gemma 2.
    """
    if dtype_override and not load_4bit:
        return {'dtype': dtype_override, 'load_4bit': False}
    if load_4bit and has_gpu:
        return {'dtype': 'float16', 'load_4bit': True}
    if has_gpu:
        return {'dtype': 'bfloat16' if bf16_ok else 'float16', 'load_4bit': False}
    return {'dtype': 'bfloat16', 'load_4bit': False}


def _load_transformers_generator(hf_model_id):
    import torch  # noqa: PLC0415 - optional heavy dependency, only for local runs
    from transformers import AutoModelForCausalLM, AutoTokenizer  # noqa: PLC0415

    token = os.environ.get('HF_TOKEN') or None
    tok = AutoTokenizer.from_pretrained(hf_model_id, token=token)
    has_gpu = torch.cuda.is_available()
    settings = local_load_settings(
        has_gpu=has_gpu,
        bf16_ok=bool(has_gpu and torch.cuda.is_bf16_supported()),
        load_4bit=os.environ.get('ANICCA_LOCAL_LOAD_4BIT') == '1',
        dtype_override=os.environ.get('ANICCA_LOCAL_DTYPE') or None,
    )
    kwargs = {
        'token': token,
        'torch_dtype': getattr(torch, settings['dtype']),
        'device_map': 'auto' if has_gpu else None,
        'low_cpu_mem_usage': True,
    }
    if settings['load_4bit']:
        from transformers import BitsAndBytesConfig  # noqa: PLC0415

        kwargs['quantization_config'] = BitsAndBytesConfig(
            load_in_4bit=True, bnb_4bit_quant_type='nf4', bnb_4bit_compute_dtype=torch.float16,
        )
    print(f'[simulator_benchmark] loading {hf_model_id} with {settings}', file=sys.stderr)
    model = AutoModelForCausalLM.from_pretrained(hf_model_id, **kwargs)
    model.eval()

    def _generate(messages, max_new_tokens):
        try:
            prompt = tok.apply_chat_template(
                messages, tokenize=False, add_generation_prompt=True, enable_thinking=False,
            )
        except Exception:
            # Some templates (e.g. Gemma) reject a system role: fold it into the user turn.
            merged = [{'role': 'user', 'content': messages[0]['content'] + '\n\n' + messages[1]['content']}]
            prompt = tok.apply_chat_template(merged, tokenize=False, add_generation_prompt=True)
        inputs = tok(prompt, return_tensors='pt').to(model.device)
        with torch.no_grad():
            out = model.generate(**inputs, max_new_tokens=max_new_tokens, do_sample=False)
        return tok.decode(out[0][inputs['input_ids'].shape[1]:], skip_special_tokens=True)

    return _generate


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


def _parse_policy_json_text(raw):
    _, visible = strip_think_block(raw)
    if not visible:
        return {'action': 'pass', 'prob_send': 0.05, 'prob_source': _ACTION_PRIOR, 'text': ''}
    cleaned = re.sub(r'^```(?:json)?\s*|\s*```$', '', visible, flags=re.DOTALL).strip()
    try:
        parsed = json.loads(cleaned)
        if isinstance(parsed, dict) and parsed.get('action') in ('pass', 'send'):
            action = parsed['action']
            if action == 'pass':
                return {'action': 'pass', 'prob_send': 0.05, 'prob_source': _ACTION_PRIOR, 'text': ''}
            msg = str(parsed.get('message') or parsed.get('text') or '').strip()
            return {'action': 'send', 'prob_send': 0.90, 'prob_source': _ACTION_PRIOR, 'text': msg}
    except json.JSONDecodeError:
        pass
    return {'action': 'send', 'prob_send': 0.90, 'prob_source': _ACTION_PRIOR, 'text': visible}


def parse_ampersand_session_items(items_payload):
    """Parse /v1/agents/sessions/{id}/items payload into action + prob_send + text."""
    raw = _extract_assistant_text(items_payload)
    return _parse_policy_json_text(raw)


def _http_json(url, *, headers, method='GET', body=None, timeout=60, retries=5):
    data = json.dumps(body).encode('utf-8') if body is not None else None
    last_exc = None
    for attempt in range(retries):
        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode('utf-8'))
        except urllib.error.HTTPError as exc:
            last_exc = exc
            detail = ''
            try:
                detail = exc.read().decode('utf-8', errors='replace')[:240]
            except Exception:
                pass
            if exc.code in (429, 500, 502, 503, 504) and attempt + 1 < retries:
                m_wait = re.search(r'retry after\s+([0-9.]+)\s+seconds', detail, re.IGNORECASE)
                wait_s = float(m_wait.group(1)) + 1.0 if m_wait else 6.5 * (attempt + 1)
                time.sleep(max(wait_s, 6.5))
                continue
            detail = ''
            try:
                detail = exc.read().decode('utf-8', errors='replace')[:240]
            except Exception:
                pass
            raise RuntimeError(f'HTTP {exc.code} on {url}: {detail}') from exc
        except urllib.error.URLError as exc:
            last_exc = exc
            if attempt + 1 < retries:
                time.sleep(2.0 * (attempt + 1))
                continue
            raise
    raise last_exc


def call_ampersand_api(
    case,
    *,
    base_url=None,
    model='ampersand-v0.1',
    timeout=60,
    poll_interval=3.0,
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
    time.sleep(6.2)
    return parse_ampersand_session_items(items)


def call_hf_inference_api(case, *, hf_model_id, timeout=45):
    """Live Hugging Face Inference Router call reading HF_TOKEN from environment."""
    hf_token = os.environ.get('HF_TOKEN')
    if not hf_token:
        raise RuntimeError('HF_TOKEN is not set')
    req_spec = build_hf_inference_request(case, hf_model_id=hf_model_id, hf_token=hf_token)
    payload = _http_json(
        req_spec['url'],
        headers=req_spec['headers'],
        method='POST',
        body=req_spec['body'],
        timeout=timeout,
    )
    choices = payload.get('choices') or []
    if not choices:
        raise RuntimeError(f'Empty choices from HF router for {hf_model_id}')
    content = (choices[0].get('message') or {}).get('content') or ''
    return _parse_policy_json_text(content)


def _std(values):
    if len(values) < 2:
        return 0.0
    mean = sum(values) / len(values)
    var = sum((v - mean) ** 2 for v in values) / len(values)
    return math.sqrt(var)


def run_simulator_benchmark(cases, adapters, *, max_workers=1):
    """Run all adapters on the exact same BenchmarkCase list without silent faking."""
    results = {}
    for name, adapter_fn in adapters.items():
        if adapter_fn is None:
            results[name] = None
            continue

        def _safe_call(case):
            try:
                return (case, adapter_fn(case), None)
            except Exception as exc:
                return (case, None, str(exc))

        if max_workers > 1 and len(cases) > 1:
            with ThreadPoolExecutor(max_workers=min(max_workers, len(cases))) as pool:
                triples = list(pool.map(_safe_call, cases))
        else:
            triples = [_safe_call(case) for case in cases]

        succeeded = [(c, o) for c, o, err in triples if err is None]
        failed = [(c.case_id, err) for c, _o, err in triples if err is not None]
        if failed:
            print(
                f'[simulator_benchmark] {name}: {len(failed)}/{len(cases)} case errors '
                f'(first={failed[0][0]}: {failed[0][1]})',
                file=sys.stderr,
            )
        if not succeeded:
            results[name] = None
            continue
        cases_for_metrics = [c for c, _o in succeeded]
        outputs = [o for _c, o in succeeded]

        action_hits = []
        abs_errs = []
        probs = []
        prior_only = any(o.get('prob_source') == _ACTION_PRIOR for o in outputs)
        promptfoo_passes = []
        case_results = []
        for case, out in zip(cases_for_metrics, outputs):
            action = out['action']
            prob_send = float(out['prob_send'])
            text = (out.get('text') or '').strip()

            action_hit = 1.0 if action == case.expected_action else 0.0
            action_hits.append(action_hit)
            abs_errs.append(abs(prob_send - case.expected_send_prob))
            probs.append(prob_send)

            if action == 'pass':
                pf_pass = 1.0
                pf_reasons = []
            else:
                grade = _grade_product_text(text)
                pf_reasons = list(grade.get('reasons') or [])
                if len(text) > PROMPTED_MESSAGE_CHAR_LIMIT and 'exceeds_prompted_char_limit' not in pf_reasons:
                    pf_reasons.append('exceeds_prompted_char_limit')
                pf_pass = 1.0 if (grade['pass'] and not pf_reasons) else 0.0
            promptfoo_passes.append(pf_pass)
            case_results.append({
                'case_id': case.case_id,
                'domain': case.domain,
                'expected_action': case.expected_action,
                'predicted_action': action,
                'action_hit': bool(action_hit),
                'prob_send': prob_send,
                'prob_source': out.get('prob_source', 'model'),
                'promptfoo_pass': bool(pf_pass),
                'promptfoo_reasons': pf_reasons,
            })

        n = len(cases_for_metrics)
        results[name] = {
            'n_cases': n,
            'n_cases_attempted': len(cases),
            'action_accuracy': sum(action_hits) / n if n else 0.0,
            'action_accuracy_ci95': wilson_interval(sum(action_hits), n),
            'send_prob_mae': None if prior_only else (sum(abs_errs) / n if n else 0.0),
            'promptfoo_pass_rate': sum(promptfoo_passes) / n if n else 0.0,
            'promptfoo_pass_rate_ci95': wilson_interval(sum(promptfoo_passes), n),
            'prob_dispersion_std': None if prior_only else _std(probs),
            'prob_source': _ACTION_PRIOR if prior_only else 'model',
            'case_results': case_results,
        }
    return results


def render_markdown_table(results):
    """Render verified benchmark summary with explicit UNMEASURED tags for unrun models.

    Proportions carry a Wilson 95% interval. Send-prob MAE and dispersion print as
    UNMEASURED when the model gave no confidence (prob_send was a fixed action prior).
    """
    lines = [
        '| Model | Cases | Action / Pass Acc [95% CI] | Send Prob MAE | Promptfoo Quality [95% CI] | Dispersion Std |',
        '| :--- | :---: | :---: | :---: | :---: | :---: |',
    ]

    def _prop(value, ci):
        if ci is None:
            return f'{value:.3f}'
        return f'{value:.3f} [{ci[0]:.2f}, {ci[1]:.2f}]'

    for name, metrics in results.items():
        if metrics is None:
            lines.append(f'| `{name}` | — | UNMEASURED | UNMEASURED | UNMEASURED | UNMEASURED |')
            continue
        mae = metrics.get('send_prob_mae')
        disp = metrics.get('prob_dispersion_std')
        attempted = metrics.get('n_cases_attempted')
        cases = f"{metrics['n_cases']}/{attempted}" if attempted else f"{metrics['n_cases']}"
        lines.append(
            f"| `{name}` | {cases} | "
            f"{_prop(metrics['action_accuracy'], metrics.get('action_accuracy_ci95'))} | "
            f"{'UNMEASURED (no model confidence)' if mae is None else f'{mae:.4f}'} | "
            f"{_prop(metrics['promptfoo_pass_rate'], metrics.get('promptfoo_pass_rate_ci95'))} | "
            f"{'UNMEASURED (no model confidence)' if disp is None else f'{disp:.3f}'} |"
        )
    return '\n'.join(lines)


def write_benchmark_receipt_json(results, output_path, *, suite_name):
    """Persist machine-verifiable JSON receipt for LEADERBOARD.md and article citations."""
    target = Path(output_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        'generated_at_utc': datetime.now(timezone.utc).isoformat(),
        'suite': suite_name,
        'is_synthetic_score': False,
        'results': results,
    }
    target.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return target


def _main():
    parser = argparse.ArgumentParser(description='Run Anicca live simulator benchmark.')
    parser.add_argument('--suite', choices=('smoke', 'full'), default='smoke')
    parser.add_argument('--max-workers', type=int, default=4)
    parser.add_argument('--out-json', default=None)
    parser.add_argument('--include-hf', action='store_true')
    parser.add_argument(
        '--local-oss', default='',
        help="Comma list of OSS registry names to run on this machine with transformers, or 'all'.",
    )
    parser.add_argument(
        '--local-weights', action='append', default=[],
        help='NAME=PATH_OR_ID: weights to load for an OSS registry entry (e.g. a merged Halo checkpoint).',
    )
    args = parser.parse_args()
    weight_overrides = dict(item.split('=', 1) for item in args.local_weights)
    local_names = (
        list(OSS_SIMULATOR_REGISTRY) if args.local_oss.strip() == 'all'
        else [n.strip() for n in args.local_oss.split(',') if n.strip()]
    )

    cases = ANICCA_FULL_BENCHMARK_CASES if args.suite == 'full' else DEFAULT_ANICCA_SMOKE_CASES
    live_adapters = {}
    if os.environ.get('AMPERSAND_API_KEY'):
        live_adapters['ampersand-v0.1'] = lambda c: call_ampersand_api(c, model='ampersand-v0.1')
        live_adapters['ampersand-tutor-v0.1'] = lambda c: call_ampersand_api(c, model='ampersand-tutor-v0.1')
    else:
        live_adapters['ampersand-v0.1'] = None
        live_adapters['ampersand-tutor-v0.1'] = None

    for oss_name, meta in OSS_SIMULATOR_REGISTRY.items():
        tid = weight_overrides.get(oss_name) or local_transformers_id(oss_name)
        if oss_name in local_names and tid:
            live_adapters[oss_name] = lambda c, mid=tid: call_local_transformers(c, hf_model_id=mid)
        elif args.include_hf and os.environ.get('HF_TOKEN'):
            hf_id = meta['hf_id']
            live_adapters[oss_name] = lambda c, mid=hf_id: call_hf_inference_api(c, hf_model_id=mid)
        else:
            live_adapters[oss_name] = None

    summary = run_simulator_benchmark(cases, live_adapters, max_workers=args.max_workers)
    if args.out_json:
        write_benchmark_receipt_json(summary, args.out_json, suite_name=args.suite)
    print(render_markdown_table(summary))
    return 0


if __name__ == '__main__':
    raise SystemExit(_main())
