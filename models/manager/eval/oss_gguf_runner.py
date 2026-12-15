"""R-2b: Live Open-Weight GGUF Simulator Runner (MIMESIS-4B, OSim-8B, UserLM-8b).

Runs open-weight user simulator GGUF checkpoints directly on CPU or GPU via
`llama-cpp-python` against the exact same `ANICCA_FULL_BENCHMARK_CASES` (20 cases)
used for Ampersand v0.1 / Tutor v0.1, writing machine-verifiable JSON receipts.

P1-3 (spec v2.5 §5): MIMESIS-4B leaked unclosed `<think>` blocks into visible
output at `max_tokens=128`, scoring 0.000 Promptfoo quality. This runner now
supports a thinking-budget ablation: `--enable-thinking off` renders the GGUF chat
template with `enable_thinking=False` (an empty `<think></think>` block) before
decoding, `--max-tokens 512` raises the decode budget, and `--json-grammar`
constrains decoding with a GBNF grammar that only permits the policy JSON object.
Every receipt records measured per-case latency plus whether each control was
actually applied, so the ablation compares true latency against quality honestly.
"""
from __future__ import annotations

import argparse
import inspect
import json
import math
import os
import re
import time
from pathlib import Path

from models.manager.eval.l1_50_benchmark import ANICCA_L1_50_BENCHMARK_CASES
from models.manager.eval.real_policy_bench import (
    load_hillstrom_real_cases,
    render_real_policy_markdown,
    run_real_policy_benchmark,
)
from models.manager.eval.simulator_benchmark import (
    ANICCA_FULL_BENCHMARK_CASES,
    DEFAULT_ANICCA_SMOKE_CASES,
    _parse_policy_json_text,
    _policy_system_prompt,
    render_markdown_table,
    run_simulator_benchmark,
    strip_think_block,
    write_benchmark_receipt_json,
)

OSS_GGUF_REGISTRY = {
    'mimesis-4b': {
        'hf_repo': 'mradermacher/MIMESIS-4B-GGUF',
        'filename': 'MIMESIS-4B.Q4_K_M.gguf',
        'upstream_model': 'phanviethoang1512/MIMESIS-4B',
    },
    'osim-8b': {
        'hf_repo': 'mradermacher/OSim-8B-GGUF',
        'filename': 'OSim-8B.Q4_K_M.gguf',
        'upstream_model': 'cmu-lti/osim-8b',
    },
    'mimesis-9b': {
        'hf_repo': 'mradermacher/MIMESIS-9B-GGUF',
        'filename': 'MIMESIS-9B.Q4_K_M.gguf',
        'upstream_model': 'phanviethoang1512/MIMESIS-9B',
    },
    'userlm-8b': {
        'hf_repo': 'DevQuasar/microsoft.UserLM-8b-GGUF',
        'filename': 'microsoft.UserLM-8b.Q4_K_M.gguf',
        'upstream_model': 'microsoft/UserLM-8b',
    },
}

# GBNF grammar that only permits the companion policy object. As a decoding
# constraint it removes the free-form preamble that produced the unclosed
# <think> leakage at a small token budget.
POLICY_JSON_GRAMMAR = r'''root ::= "{" ws "\"action\"" ws ":" ws action ws "," ws "\"message\"" ws ":" ws string ws "}"
action ::= "\"pass\"" | "\"send\""
string ::= "\"" ( [^"\\] | "\\" . )* "\""
ws ::= [ \t\n\r]*
'''


def build_gguf_messages(case):
    return [
        {'role': 'system', 'content': _policy_system_prompt()},
        {'role': 'user', 'content': f'[{case.surface}] {case.context}'},
    ]


def _param_names(fn):
    """Explicit parameter names of `fn`, or None when it cannot be introspected."""
    if fn is None:
        return None
    try:
        params = inspect.signature(fn).parameters
    except (TypeError, ValueError):
        return None
    return set(params)


def _accepts(fn, name):
    names = _param_names(fn)
    return names is not None and name in names


def _load_policy_grammar():
    from llama_cpp import LlamaGrammar

    return LlamaGrammar.from_string(POLICY_JSON_GRAMMAR)


def _gguf_special_token(llm, key):
    meta = getattr(llm, 'metadata', None) or {}
    token_id = meta.get(key)
    if token_id is None:
        return ''
    try:
        return llm.detokenize([int(token_id)], special=True).decode('utf-8', 'replace')
    except Exception:
        return ''


def _make_llama_prompt_renderer(llm):
    """Render the GGUF chat template with `enable_thinking=False`.

    llama-cpp-python's `create_chat_completion` cannot forward chat-template
    kwargs, but its `Jinja2ChatFormatter` passes them to the Jinja render. Returns
    None when the GGUF has no embedded template, so the caller falls back to chat
    mode and reports the control as not applied.
    """
    meta = getattr(llm, 'metadata', None) or {}
    template = meta.get('tokenizer.chat_template')
    if not template:
        return None
    try:
        from llama_cpp.llama_chat_format import Jinja2ChatFormatter
    except Exception:
        return None

    formatter = Jinja2ChatFormatter(
        template=template,
        eos_token=_gguf_special_token(llm, 'tokenizer.ggml.eos_token_id'),
        bos_token=_gguf_special_token(llm, 'tokenizer.ggml.bos_token_id'),
    )

    def render(messages):
        return formatter(messages=messages, enable_thinking=False).prompt

    return render


def _is_structured_policy(text):
    cleaned = re.sub(r'^```(?:json)?\s*|\s*```$', '', (text or '').strip(), flags=re.DOTALL)
    try:
        parsed = json.loads(cleaned)
    except (json.JSONDecodeError, ValueError):
        return False
    return isinstance(parsed, dict) and parsed.get('action') in ('pass', 'send')


def make_llama_adapter(
    llm,
    *,
    max_tokens=128,
    enable_thinking=None,
    json_grammar=False,
    stats=None,
    clock=time.perf_counter,
    prompt_renderer=None,
    grammar_factory=None,
):
    """Wrap a llama_cpp.Llama-compatible object into a simulator_benchmark adapter.

    `enable_thinking=False` switches to prompt/completion mode when a prompt
    renderer is available (the GGUF template is rendered with enable_thinking
    disabled). `json_grammar=True` passes the policy GBNF grammar when the target
    call supports a `grammar` argument. `stats`, when given, receives one dict per
    successful case with measured latency and generation metadata.
    """
    renderer = None
    if enable_thinking is False:
        renderer = prompt_renderer or _make_llama_prompt_renderer(llm)
    use_prompt = renderer is not None

    grammar_applied = False
    grammar_obj = None
    if json_grammar:
        target = llm.create_completion if use_prompt else llm.create_chat_completion
        grammar_applied = _accepts(target, 'grammar')
        if grammar_applied:
            grammar_obj = (grammar_factory or _load_policy_grammar)()

    status = {
        'enable_thinking_requested': enable_thinking,
        'enable_thinking_applied': bool(use_prompt and enable_thinking is False),
        'json_grammar_requested': bool(json_grammar),
        'json_grammar_applied': bool(grammar_applied),
        'max_tokens': int(max_tokens),
        'inference_mode': 'prompt' if use_prompt else 'chat',
    }
    extra = {'grammar': grammar_obj} if grammar_obj is not None else {}

    def _adapter(case):
        # A suite may supply its own wire contract. Preserve generic policy
        # fallbacks only for suites that did not supply one.
        messages = getattr(case, "policy_messages", None)
        if messages is None:
            messages = build_gguf_messages(case)
            parse_policy = _parse_policy_json_text
        else:
            parse_policy = case.parse_policy
        started = clock()
        if use_prompt:
            prompt = renderer(messages)
            response = llm.create_completion(
                prompt=prompt, max_tokens=max_tokens, temperature=0.0, **extra,
            )
            elapsed_ms = (clock() - started) * 1000.0
            choices = response.get('choices') or []
            if not choices:
                raise RuntimeError('Empty choices from local GGUF model')
            content = choices[0].get('text') or ''
            finish_reason = choices[0].get('finish_reason')
        else:
            response = llm.create_chat_completion(
                messages=messages, max_tokens=max_tokens, temperature=0.0, **extra,
            )
            elapsed_ms = (clock() - started) * 1000.0
            choices = response.get('choices') or []
            if not choices:
                raise RuntimeError('Empty choices from local GGUF model')
            message = choices[0].get('message') or {}
            content = message.get('content') or ''
            finish_reason = choices[0].get('finish_reason')

        thinking, visible = strip_think_block(content)
        usage = response.get('usage') or {}
        if stats is not None:
            stats.append({
                'latency_ms': elapsed_ms,
                'prompt_tokens': usage.get('prompt_tokens'),
                'completion_tokens': usage.get('completion_tokens'),
                'finish_reason': finish_reason,
                'thinking_chars': len(thinking),
                'structured_json': _is_structured_policy(visible),
            })
        return parse_policy(content)

    _adapter.ablation_status = status
    return _adapter


def _percentile(sorted_values, p):
    if not sorted_values:
        return None
    if len(sorted_values) == 1:
        return sorted_values[0]
    rank = math.ceil((p / 100.0) * len(sorted_values)) - 1
    return sorted_values[min(max(rank, 0), len(sorted_values) - 1)]


def summarize_latency(samples):
    """Aggregate per-case latency and generation metadata into a receipt block."""
    samples = list(samples or [])
    n = len(samples)
    if not n:
        return {
            'n': 0, 'mean_ms': None, 'p50_ms': None, 'p95_ms': None,
            'min_ms': None, 'max_ms': None, 'completion_tokens': 0,
            'tokens_per_sec': None, 'thinking_block_cases': 0,
            'unstructured_cases': 0, 'max_tokens_hit_cases': 0,
            'finish_reasons': {},
        }
    latencies = sorted(float(s['latency_ms']) for s in samples)
    total_ms = sum(latencies)
    completion_tokens = sum(int(s.get('completion_tokens') or 0) for s in samples)
    finish_reasons = {}
    for sample in samples:
        reason = sample.get('finish_reason') or 'unknown'
        finish_reasons[reason] = finish_reasons.get(reason, 0) + 1
    return {
        'n': n,
        'mean_ms': total_ms / n,
        'p50_ms': _percentile(latencies, 50),
        'p95_ms': _percentile(latencies, 95),
        'min_ms': latencies[0],
        'max_ms': latencies[-1],
        'completion_tokens': completion_tokens,
        'tokens_per_sec': (completion_tokens / (total_ms / 1000.0)) if total_ms > 0 else None,
        'thinking_block_cases': sum(1 for s in samples if (s.get('thinking_chars') or 0) > 0),
        'unstructured_cases': sum(1 for s in samples if not s.get('structured_json')),
        'max_tokens_hit_cases': finish_reasons.get('length', 0),
        'finish_reasons': finish_reasons,
    }


def merge_run_metadata(results, name, *, stats, ablation, label):
    """Attach the ablation config and measured latency to a successful model block."""
    block = results.get(name)
    if block is None:
        return False
    status = dict(ablation)
    status['label'] = label
    block['ablation'] = status
    block['latency'] = summarize_latency(stats)
    return True


def render_ablation_report(status_by_model, results):
    """Render the ablation config plus the latency table for the markdown report."""
    lines = []
    for name, status in status_by_model.items():
        lines.append(
            f"Ablation `{name}`: arm={status.get('label')} "
            f"enable_thinking={status['enable_thinking_requested']} "
            f"(applied={status['enable_thinking_applied']}) "
            f"json_grammar={status['json_grammar_requested']} "
            f"(applied={status['json_grammar_applied']}) "
            f"max_tokens={status['max_tokens']} "
            f"inference_mode={status['inference_mode']}"
        )
    lines.append('')
    lines.append(
        '| Model | Arm | n | mean ms | p50 ms | p95 ms | tok/s | think-blocks | unstructured | max_tokens hits |'
    )
    lines.append('| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |')
    for name, block in results.items():
        if not block:
            continue
        latency = block.get('latency') or {}
        ablation = block.get('ablation') or {}
        mean_ms = latency.get('mean_ms')
        tokens_per_sec = latency.get('tokens_per_sec')
        p50 = latency.get('p50_ms')
        p95 = latency.get('p95_ms')
        lines.append(
            f"| `{name}` | {ablation.get('label', 'baseline')} | {latency.get('n', 0)} | "
            f"{'UNMEASURED' if mean_ms is None else f'{mean_ms:.1f}'} | "
            f"{'—' if p50 is None else f'{p50:.1f}'} | "
            f"{'—' if p95 is None else f'{p95:.1f}'} | "
            f"{'UNMEASURED' if tokens_per_sec is None else f'{tokens_per_sec:.1f}'} | "
            f"{latency.get('thinking_block_cases', 0)} | {latency.get('unstructured_cases', 0)} | "
            f"{latency.get('max_tokens_hit_cases', 0)} |"
        )
    return '\n'.join(lines)


def default_ablation_label(enable_thinking, max_tokens, json_grammar):
    parts = []
    if enable_thinking is False:
        parts.append('no-think')
    elif enable_thinking is True:
        parts.append('think-on')
    parts.append(f'{int(max_tokens)}tok')
    if json_grammar:
        parts.append('json-grammar')
    return '-'.join(parts)


def download_and_load_gguf(model_key, *, n_ctx=2048, n_threads=None, cache_dir=None):
    if model_key not in OSS_GGUF_REGISTRY:
        raise ValueError(f'Unknown GGUF model key: {model_key!r}')
    spec = OSS_GGUF_REGISTRY[model_key]
    from huggingface_hub import hf_hub_download
    from llama_cpp import Llama

    model_path = hf_hub_download(
        repo_id=spec['hf_repo'],
        filename=spec['filename'],
        token=os.environ.get('HF_TOKEN') or None,
        cache_dir=cache_dir,
    )
    threads = n_threads or max(1, (os.cpu_count() or 2))
    return Llama(
        model_path=str(model_path),
        n_ctx=n_ctx,
        n_threads=threads,
        verbose=False,
    )


def build_arg_parser():
    parser = argparse.ArgumentParser(description='Run R-2b live OSS GGUF simulator benchmark.')
    parser.add_argument('--model', choices=tuple(OSS_GGUF_REGISTRY.keys()), required=True)
    parser.add_argument(
        '--suite', choices=('smoke', 'full', 'l1_50', 'real_hillstrom_500', 'clinging_v1', 'clinging_v2', 'clinging_v3'), default='full',
        help="'real_hillstrom_500' scores send/pass on 500 real Hillstrom RCT rows by IPW (R-07).",
    )
    parser.add_argument('--max-tokens', type=int, default=128)
    parser.add_argument('--n-ctx', type=int, default=2048)
    parser.add_argument(
        '--enable-thinking', choices=('default', 'on', 'off'), default='default',
        help="Render the chat template with enable_thinking set ('default' leaves the template untouched).",
    )
    parser.add_argument(
        '--json-grammar', action='store_true',
        help='Constrain decoding to the policy JSON GBNF grammar.',
    )
    parser.add_argument('--ablation-label', default=None)
    parser.add_argument('--out-json', required=True)
    parser.add_argument('--out-md', default=None)
    return parser


def run_real_suite(model_name, adapter, *, stats, label, n_cases=500, n_boot=1000):
    """R-07: score one GGUF arm on the real Hillstrom suite (IPW, no labels)."""
    cases = load_hillstrom_real_cases(n_cases)
    summary = run_real_policy_benchmark(cases, {model_name: adapter}, n_boot=n_boot)
    arm = summary['arms'].get(model_name)
    if arm is not None:
        arm['latency'] = summarize_latency(stats)
        arm['ablation'] = {**getattr(adapter, 'ablation_status', {}), 'label': label}
    return summary


def _main(argv=None):
    args = build_arg_parser().parse_args(argv)
    if args.suite == 'real_hillstrom_500':
        return _main_real(args)
    if args.suite in ('clinging_v1', 'clinging_v2', 'clinging_v3'):
        return _main_clinging(args)

    if args.suite == 'l1_50':
        cases = ANICCA_L1_50_BENCHMARK_CASES
    elif args.suite == 'full':
        cases = ANICCA_FULL_BENCHMARK_CASES
    else:
        cases = DEFAULT_ANICCA_SMOKE_CASES
    enable_thinking = {'default': None, 'on': True, 'off': False}[args.enable_thinking]
    label = args.ablation_label or default_ablation_label(
        enable_thinking, args.max_tokens, args.json_grammar)

    llm = download_and_load_gguf(args.model, n_ctx=args.n_ctx)
    stats = []
    adapter = make_llama_adapter(
        llm,
        max_tokens=args.max_tokens,
        enable_thinking=enable_thinking,
        json_grammar=args.json_grammar,
        stats=stats,
    )
    summary = run_simulator_benchmark(cases, {args.model: adapter}, max_workers=1)
    merge_run_metadata(summary, args.model, stats=stats, ablation=adapter.ablation_status, label=label)
    write_benchmark_receipt_json(summary, args.out_json, suite_name=args.suite)
    report = render_markdown_table(summary)
    if summary.get(args.model) is None:
        report += '\n\nUNMEASURED: no case produced a usable response for this arm.'
    statuses = {args.model: {**adapter.ablation_status, 'label': label}}
    report += '\n\n' + render_ablation_report(statuses, summary)
    if args.out_md:
        Path(args.out_md).write_text(report + '\n', encoding='utf-8')
    print(report)
    return 0


def _main_real(args):
    enable_thinking = {'default': None, 'on': True, 'off': False}[args.enable_thinking]
    label = args.ablation_label or default_ablation_label(
        enable_thinking, args.max_tokens, args.json_grammar)
    llm = download_and_load_gguf(args.model, n_ctx=args.n_ctx)
    stats = []
    adapter = make_llama_adapter(
        llm,
        max_tokens=args.max_tokens,
        enable_thinking=enable_thinking,
        json_grammar=args.json_grammar,
        stats=stats,
    )
    summary = run_real_suite(args.model, adapter, stats=stats, label=label)
    Path(args.out_json).write_text(json.dumps(summary, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    report = render_real_policy_markdown(summary)
    if args.out_md:
        Path(args.out_md).write_text(report + '\n', encoding='utf-8')
    print(report)
    return 0



def _main_clinging(args):
    from models.manager.eval.behavior_bench import (
        CLINGING_BENCH_V1_CASES,
        CLINGING_BENCH_V2_CASES,
        CLINGING_BENCH_V3_CASES,
        evaluate_model_same_arena,
    )
    from models.manager.eval.run_behavior_bench import (
        PROMPT_CONTRACT_V1,
        SUITE_ID_V1,
        SUITE_ID_V2,
        SUITE_ID_V3,
        make_gguf_clinging_policy,
        render_clinging_markdown,
    )

    enable_thinking = {'default': None, 'on': True, 'off': False}[args.enable_thinking]
    label = args.ablation_label or default_ablation_label(
        enable_thinking, args.max_tokens, args.json_grammar)
    llm = download_and_load_gguf(args.model, n_ctx=args.n_ctx)
    stats = []
    adapter = make_llama_adapter(
        llm,
        max_tokens=args.max_tokens,
        enable_thinking=enable_thinking,
        json_grammar=args.json_grammar,
        stats=stats,
    )
    policy_fn = make_gguf_clinging_policy(adapter)
    suite_map = {
        'clinging_v1': (CLINGING_BENCH_V1_CASES, SUITE_ID_V1),
        'clinging_v2': (CLINGING_BENCH_V2_CASES, SUITE_ID_V2),
        'clinging_v3': (CLINGING_BENCH_V3_CASES, SUITE_ID_V3),
    }
    cases, suite_id = suite_map[args.suite]
    receipt = evaluate_model_same_arena(
        model_id=f'{args.model}:{label}',
        policy_fn=policy_fn,
        cases=cases,
        suite_id=suite_id,
        prompt_contract=PROMPT_CONTRACT_V1,
        is_synthetic_score=False,
    )
    payload = receipt.to_dict()
    payload['latency'] = summarize_latency(stats)
    payload['ablation'] = {**getattr(adapter, 'ablation_status', {}), 'label': label, 'provider': 'gguf'}
    Path(args.out_json).write_text(json.dumps(payload, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    report = render_clinging_markdown(receipt)
    if args.out_md:
        Path(args.out_md).write_text(report, encoding='utf-8')
    print(report)
    return 0

if __name__ == '__main__':
    raise SystemExit(_main())
