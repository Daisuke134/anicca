#!/usr/bin/env python3
"""
check_llm.py: test the model plumbing end to end against a local fake server. No key, no spend.

    python tests/check_llm.py            # both protocols (Anthropic needs: pip install -r requirements-anthropic.txt)
    python tests/check_llm.py openai     # just one

For each protocol it starts tests/mock_llm_server.py on a free local port, runs a short life with
live.py pointed at it (fake keys), and checks that:
  - the life finishes, and llm.jsonl holds the prompts and replies;
  - some model decisions became plans, and the bad replies the server sends on purpose (errors,
    no JSON, refusals) fell back to the free logic without stopping the life;
  - the fake key appears in no file of the run;
  - OpenAI: a 400 about max_tokens is retried with max_completion_tokens, and the call cap holds;
  - Anthropic: no temperature, top_p, top_k or thinking is sent, effort goes in output_config,
    and there is no assistant prefill.
"""
from __future__ import annotations

import csv
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
KIT = HERE.parent
sys.path.insert(0, str(HERE))
from mock_llm_server import serve  # noqa: E402

FAKE_OPENAI_KEY = "fake-openai-key-for-tests-DO-NOT-LEAK-1234"
FAKE_ANTHROPIC_KEY = "fake-anthropic-key-for-tests-DO-NOT-LEAK-5678"


def run_life(env, out_dir, name, days=6, every=12):
    cmd = [sys.executable, "live.py", "--days", str(days), "--llm-every", str(every), "--quiet",
           "--runs-dir", str(out_dir), "--name", name, "--seed", "3"]
    t0 = time.time()
    p = subprocess.run(cmd, cwd=KIT, env=env, capture_output=True, text=True, timeout=600)
    return p, time.time() - t0, out_dir / name


PROVIDER_PREFIXES = ("OPENAI_", "ANTHROPIC_", "LLM_")


def scrub_env():
    env = dict(os.environ)
    for name in [n for n in env if n.startswith(PROVIDER_PREFIXES)]:
        del env[name]
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return env


def check(cond, what, fails):
    print(("  ok    " if cond else "  FAIL  ") + what)
    if not cond:
        fails.append(what)


def common_checks(run, key, fails, min_calls=10):
    llm = run / "llm.jsonl"
    check(llm.exists(), "llm.jsonl written", fails)
    recs = [json.loads(line) for line in open(llm)] if llm.exists() else []
    calls = [r for r in recs if "messages" in r]
    check(len(calls) >= min_calls, f"{len(calls)} calls logged with prompt and reply", fails)
    check(all(r.get("provider") and r.get("model") and "latency_s" in r for r in calls),
          "each call logs provider, model and latency", fails)
    check(any(r.get("usage") for r in calls), "token usage logged where the server returns it", fails)
    check(any(r.get("error") for r in calls) or any("note" in r for r in recs),
          "failed or unusable replies are logged", fails)
    events = [json.loads(line) for line in open(run / "log.jsonl")]
    plans = [e for e in events if e["kind"] == "llm_plan"]
    falls = [e for e in events if e["kind"] == "llm"]
    check(len(plans) > 0, f"{len(plans)} model replies became plans", fails)
    check(len(falls) > 0, f"bad replies fell back to the free logic ({falls[-1]['msg'] if falls else 'none'})", fails)
    meta = json.loads((run / "run.json").read_text())
    check(meta["status"] == "finished", f"the life finished (status {meta['status']!r})", fails)
    with open(run / "vitals.csv") as f:
        rows = list(csv.DictReader(f))
    check(int(rows[-1]["llm_calls"]) > 0, f"vitals.csv counts model calls ({rows[-1]['llm_calls']})", fails)
    leaked = [p.name for p in run.rglob("*") if p.is_file() and key.encode() in p.read_bytes()]
    check(not leaked, "the key appears in no file of the run" + (f" (found in {leaked})" if leaked else ""), fails)
    heads = [p.name for p in run.rglob("*") if p.is_file() and b"Authorization" in p.read_bytes()]
    check(not heads, "no headers in any file of the run", fails)
    return calls


def test_openai(tmp, fails):
    print("OpenAI-compatible protocol (/v1/chat/completions)")
    srv, st = serve(0, reject_max_tokens=True)
    port = srv.server_address[1]
    env = scrub_env()
    env.update({"LLM_PROVIDER": "auto", "OPENAI_BASE_URL": f"http://127.0.0.1:{port}/v1",
                "OPENAI_API_KEY": FAKE_OPENAI_KEY, "OPENAI_MODEL": "mock-model", "LLM_MAX_CALLS": "40",
                "LLM_TEMPERATURE": "0.7"})
    p, secs, run = run_life(env, tmp, "mock-openai")
    srv.shutdown()
    print(f"  live.py exit {p.returncode} in {secs:.1f} s; server saw {st.stats['openai']} requests")
    if p.returncode != 0:
        print(p.stdout[-2000:], p.stderr[-2000:])
        fails.append("openai: live.py failed")
        return
    calls = common_checks(run, FAKE_OPENAI_KEY, fails)
    check(st.stats["rejected_max_tokens"] == 1 and st.stats["saw_max_completion_tokens"] > 0,
          "a 400 about max_tokens is retried once with max_completion_tokens, which then sticks", fails)
    check(len(calls) <= 40 and any("LLM_MAX_CALLS=40 reached" in json.dumps(r) for r in
                                    map(json.loads, open(run / "llm.jsonl"))),
          f"LLM_MAX_CALLS=40 holds ({len(calls)} calls) and is logged when reached", fails)
    check(st.stats["saw_auth"] > 0, "the key is sent to the server (as a header)", fails)


def test_anthropic(tmp, fails):
    print("Anthropic protocol (/v1/messages, through the anthropic SDK)")
    probe = subprocess.run([sys.executable, "-c", "import anthropic; print(anthropic.__version__)"],
                           capture_output=True, text=True)
    if probe.returncode != 0:
        print("  skip  the anthropic package is not installed (pip install -r requirements-anthropic.txt)")
        return "skipped"
    print(f"  anthropic SDK {probe.stdout.strip()}")
    srv, st = serve(0)
    port = srv.server_address[1]
    env = scrub_env()
    env.update({"ANTHROPIC_BASE_URL": f"http://127.0.0.1:{port}", "ANTHROPIC_API_KEY": FAKE_ANTHROPIC_KEY,
                "ANTHROPIC_MODEL": "claude-haiku-5-5", "ANTHROPIC_EFFORT": "low", "LLM_TIMEOUT": "20"})
    p, secs, run = run_life(env, tmp, "mock-anthropic")
    srv.shutdown()
    print(f"  live.py exit {p.returncode} in {secs:.1f} s; server saw {st.stats['anthropic']} requests")
    if p.returncode != 0:
        print(p.stdout[-2000:], p.stderr[-2000:])
        fails.append("anthropic: live.py failed")
        return
    common_checks(run, FAKE_ANTHROPIC_KEY, fails)
    check(not st.stats["forbidden_params"], "no temperature, top_p, top_k or thinking sent", fails)
    check(st.stats["saw_output_config"] == st.stats["anthropic"], "ANTHROPIC_EFFORT sent as output_config", fails)
    check(st.stats["saw_prefill"] == 0, "no assistant prefill", fails)
    check(st.stats["refusals_sent"] > 0, f"refusals were sent ({st.stats['refusals_sent']}) and the life went on",
          fails)


def main():
    which = sys.argv[1:] or ["openai", "anthropic"]
    tmp = Path(tempfile.mkdtemp(prefix="society-llm-test-"))
    fails, skipped = [], []
    try:
        if "openai" in which:
            test_openai(tmp, fails)
        if "anthropic" in which and test_anthropic(tmp, fails) == "skipped":
            skipped.append("Anthropic (package not installed)")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    note = f" (skipped: {', '.join(skipped)})" if skipped else ""
    print(f"\nPASS{note}" if not fails else f"\nFAIL: {len(fails)} check(s) failed{note}")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
