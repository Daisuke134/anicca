"""R-2b: Live Open-Weight GGUF Simulator Runner (MIMESIS-4B, OSim-8B, UserLM-8b).

Runs open-weight user simulator GGUF checkpoints directly on CPU or GPU via
`llama-cpp-python` against the exact same `ANICCA_FULL_BENCHMARK_CASES` (20 cases)
used for Ampersand v0.1 / Tutor v0.1, writing machine-verifiable JSON receipts.
"""
from __future__ import annotations

import argparse
import os
from pathlib import Path

from models.manager.eval.l1_50_benchmark import ANICCA_L1_50_BENCHMARK_CASES
from models.manager.eval.simulator_benchmark import (
    ANICCA_FULL_BENCHMARK_CASES,
    DEFAULT_ANICCA_SMOKE_CASES,
    _parse_policy_json_text,
    _policy_system_prompt,
    render_markdown_table,
    run_simulator_benchmark,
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
    'userlm-8b': {
        'hf_repo': 'DevQuasar/microsoft.UserLM-8b-GGUF',
        'filename': 'microsoft.UserLM-8b.Q4_K_M.gguf',
        'upstream_model': 'microsoft/UserLM-8b',
    },
}


def build_gguf_messages(case):
    return [
        {'role': 'system', 'content': _policy_system_prompt()},
        {'role': 'user', 'content': f'[{case.surface}] {case.context}'},
    ]


def make_llama_adapter(llm, *, max_tokens=128):
    """Wrap a llama_cpp.Llama-compatible callable into a simulator_benchmark adapter."""
    def _adapter(case):
        resp = llm.create_chat_completion(
            messages=build_gguf_messages(case),
            max_tokens=max_tokens,
            temperature=0.0,
        )
        choices = resp.get('choices') or []
        if not choices:
            raise RuntimeError('Empty choices from local GGUF model')
        content = (choices[0].get('message') or {}).get('content') or ''
        return _parse_policy_json_text(content)

    return _adapter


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


def _main():
    parser = argparse.ArgumentParser(description='Run R-2b live OSS GGUF simulator benchmark.')
    parser.add_argument('--model', choices=tuple(OSS_GGUF_REGISTRY.keys()), required=True)
    parser.add_argument('--suite', choices=('smoke', 'full', 'l1_50'), default='full')
    parser.add_argument('--max-tokens', type=int, default=128)
    parser.add_argument('--n-ctx', type=int, default=2048)
    parser.add_argument('--out-json', required=True)
    parser.add_argument('--out-md', default=None)
    args = parser.parse_args()

    cases = ANICCA_L1_50_BENCHMARK_CASES if args.suite == 'l1_50' else (ANICCA_FULL_BENCHMARK_CASES if args.suite == 'full' else DEFAULT_ANICCA_SMOKE_CASES)
    llm = download_and_load_gguf(args.model, n_ctx=args.n_ctx)
    adapter = make_llama_adapter(llm, max_tokens=args.max_tokens)
    summary = run_simulator_benchmark(cases, {args.model: adapter}, max_workers=1)
    write_benchmark_receipt_json(summary, args.out_json, suite_name=args.suite)
    table = render_markdown_table(summary)
    if args.out_md:
        Path(args.out_md).write_text(table + '\n', encoding='utf-8')
    print(table)
    return 0


if __name__ == '__main__':
    raise SystemExit(_main())
