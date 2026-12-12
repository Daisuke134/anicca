"""R-08 CPU probe. Run python -m models.manager.simulation.youtube_live_benchmark MODEL.gguf.

Times fixture ingestion through the decision and text chunk preparation on a
loaded model. No YouTube request, speech synthesis, playback or audience data.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import statistics
import time
from typing import Callable

from models.manager.simulation.youtube_live_runner import LiveChatMessage, YouTubeLiveProductionRunner

# Match the live prompt: silence has an empty message, speech has 1–120 characters.
_GRAMMAR = r'''root ::= "{\"action\":\"" (pass | send) "}"
pass ::= "pass\",\"message\":\"\""
send ::= "send\",\"message\":\"" [^"\\\x00-\x1F]{1,120} "\""
'''
_WINDOWS = (("help?",), ("草", "笑", "www"), (), ("help?", "迷", "hi", "hi", "hi")) * 3


def measure_windows(generate: Callable[[str], str], *, clock=time.perf_counter) -> dict:
    runner = YouTubeLiveProductionRunner(dry_run=True)
    rows = []
    errors = within_budget = 0
    for i, texts in enumerate(_WINDOWS):
        now = 11.0 * i
        started = clock()
        for j, text in enumerate(texts):
            runner.ingest_message(LiveChatMessage(f"{i}-{j}", f"viewer-{j}", text, now))
        receipt = runner.decide_with_model(window_id=f"w{i}", now_sec=now + 1, generate=generate)
        elapsed = (clock() - started) * 1000
        valid = receipt.guardrail_reason in ("ok", "model_pass")
        errors += not valid
        within_budget += valid and receipt.latency_ok and elapsed < runner.latency_budget_ms
        rows.append({
            "window_id": receipt.window_id,
            "model_ms": receipt.latency_ms,
            "decision_ms": round(elapsed, 2),
            "decision": receipt.decision,
            "reason": receipt.guardrail_reason,
            "chunk_count": len(receipt.tts_chunks),
        })
    return {
        "is_synthetic": runner.is_synthetic,
        "scope": "fixture ingestion through decision and text chunking, no audio or broadcast",
        "budget_ms_exclusive": runner.latency_budget_ms,
        "within_budget": within_budget,
        "errors": errors,
        "median_decision_ms": statistics.median(row["decision_ms"] for row in rows),
        "windows": rows,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", type=Path)
    args = parser.parse_args()
    import llama_cpp

    with args.model.open("rb") as model_file:
        digest = hashlib.file_digest(model_file, "sha256").hexdigest()
    llm = llama_cpp.Llama(
        model_path=str(args.model), n_ctx=512, n_gpu_layers=0,
        n_threads=2, n_threads_batch=2, verbose=False,
    )
    grammar = llama_cpp.LlamaGrammar.from_string(_GRAMMAR, verbose=False)
    seeds = iter(range(42, 42 + len(_WINDOWS)))

    def generate(prompt: str) -> str:
        result = llm.create_chat_completion(
            messages=[
                {"role": "system", "content": "Offer brief encouragement when viewers ask for help. "
                                              "Stay silent during laughter or when chat is empty."},
                {"role": "user", "content": prompt},
            ],
            temperature=0.8, seed=next(seeds), max_tokens=64, grammar=grammar,
        )
        return result["choices"][0]["message"]["content"]

    report = measure_windows(generate)
    report.update(model=args.model.name, sha256=digest, llama_cpp=llama_cpp.__version__, device="cpu")
    print(json.dumps(report, indent=2))
    return int(report["within_budget"] != len(_WINDOWS))


if __name__ == "__main__":
    raise SystemExit(main())
