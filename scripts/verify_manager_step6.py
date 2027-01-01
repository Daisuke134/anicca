#!/usr/bin/env python3
"""Fixture-only Manager Step 1–5 rehearsal on an isolated Mac checkout."""
import argparse
import ast
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ORIGIN = "https://github.com/Daisuke134/anicca.git"
FIXTURES = (
    "models/manager/streams/tests/test_live_stream_bridge_e2e.py",
    "models/manager/voice/tests/test_realtime_voice_live_e2e.py",
    "models/manager/graph/tests/test_live_world_pipeline_e2e.py",
    "models/manager/eval/tests/test_langfuse_live_bridge_e2e.py",
    "models/manager/eval/tests/test_posttrain_promotion_pipeline_e2e.py",
)
SILERO_SHA256 = "f6f4407b41e05e277e7f5cfd9b9ae957b1dfe763c6076a934734c0b448e09b31"
SILERO_CACHE = Path("/tmp/silero_test")
SURFACES = {"home", "chat", "push", "poyo_tap", "bluesky_stream",
            "youtube_live", "voice_stream", "browser_aside"}
SANDBOX = """(version 1)
(allow default)
(deny network*)
(allow network-bind (local ip "localhost:*"))
(allow network-inbound (local ip "localhost:*"))
(allow network-outbound (remote ip "localhost:*"))
"""
PROBE = """import errno, socket
with socket.socket() as listener:
    listener.bind(('127.0.0.1', 0))
    listener.listen()
    with socket.create_connection(listener.getsockname(), timeout=2):
        pass
try:
    socket.create_connection(('192.0.2.1', 443), timeout=2)
except OSError as exc:
    if exc.errno not in (errno.EPERM, errno.EACCES):
        raise
else:
    raise RuntimeError('network sandbox did not block non-loopback')
"""
TEST = """import json, sys, unittest
from pathlib import Path
root = Path.cwd()
sys.path.insert(0, str(root))
fixtures = [Path(p).with_suffix('').as_posix().replace('/', '.') for p in sys.argv[1:]]
suite = unittest.defaultTestLoader.loadTestsFromNames(fixtures)
result = unittest.TextTestRunner(verbosity=1).run(suite)
print('STEP6_COUNTS=' + json.dumps(dict(
    executed=result.testsRun-len(result.skipped),
    skipped=len(result.skipped), failures=len(result.failures),
    errors=len(result.errors)), sort_keys=True))
raise SystemExit(0 if result.wasSuccessful() and not result.skipped and result.testsRun else 1)
"""

def pin(value):
    if not re.fullmatch(r"[0-9a-f]{40}", value):
        raise argparse.ArgumentTypeError("an immutable full lowercase commit SHA is required")
    return value

def run(argv, cwd, *, env=None, check=True, timeout=300):
    return subprocess.run(argv, cwd=cwd, env=env, check=check, text=True,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout)

def assert_surfaces(source):
    module = ast.parse(source)
    tables = [n.value for n in module.body if isinstance(n, ast.Assign) and
              any(isinstance(t, ast.Name) and t.id == "_V2_SURFACES" for t in n.targets)]
    if len(tables) != 1 or not SURFACES.issubset(ast.literal_eval(tables[0])):
        raise ValueError("decision-record surface union incomplete")

@contextmanager
def pinned_silero(artifact):
    # The upstream fixture uses a fixed path. Never reuse or alter a shared cache.
    if os.path.lexists(SILERO_CACHE):
        raise FileExistsError("preexisting Silero cache was not touched")
    if artifact is None:
        yield None
        return
    payload = artifact.read_bytes()
    if hashlib.sha256(payload).hexdigest() != SILERO_SHA256:
        raise ValueError("Silero artifact pin mismatch")
    SILERO_CACHE.mkdir(mode=0o700)
    model = SILERO_CACHE / "silero_vad.onnx"
    try:
        with model.open("xb") as stream:
            stream.write(payload)
        yield SILERO_SHA256
    finally:
        model.unlink()
        SILERO_CACHE.rmdir()

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", required=True, type=pin)
    parser.add_argument("--step", action="append", required=True, type=pin,
                        help="one immutable SHA for each step in 1…5 order")
    parser.add_argument("--silero-artifact", type=Path, help="already-downloaded pinned Silero v6.3 ONNX artifact")
    args = parser.parse_args(argv)
    if len(args.step) != 5 or len(set([args.base, *args.step])) != 6:
        parser.error("provide five distinct step SHAs and a distinct base")
    receipt = {"schema": 1, "mode": "synthetic_loopback_only", "production_evidence": False,
               "base": args.base, "steps": args.step, "result": "BLOCKED",
               "fixture_files": list(FIXTURES)}
    if sys.platform != "darwin" or not Path("/usr/bin/sandbox-exec").exists():
        receipt["reason"] = "macOS loopback-only sandbox unavailable"
        print(json.dumps(receipt, sort_keys=True))
        return 2
    with tempfile.TemporaryDirectory(prefix="manager-step6-") as tmp:
        root = Path(tmp); source = root / "source"; source.mkdir()
        home = root / "home"; home.mkdir()
        profile = root / "loopback.sb"; profile.write_text(SANDBOX)
        env = {"PATH": "/usr/bin:/bin", "HOME": str(home), "TMPDIR": str(root),
               "PYTHONNOUSERSITE": "1", "HF_HUB_OFFLINE": "1",
               "TRANSFORMERS_OFFLINE": "1", "LANG": "C.UTF-8"}
        box = ["/usr/bin/sandbox-exec", "-f", str(profile), sys.executable]
        def git(*cmd, check=True):
            return run(["git", "-c", "core.hooksPath=/dev/null", *cmd], source,
                       check=check, timeout=420)
        try:
            run([*box, "-c", PROBE], source, env=env, timeout=10)
            git("init", "-q")
            git("remote", "add", "origin", ORIGIN)
            # Fetch pinned public source before executing anything; do not fetch from moving refs.
            git("fetch", "--no-tags", "--depth=128", "--filter=blob:none", "origin",
                args.base, *args.step)
            for sha in (args.base, *args.step):
                if git("rev-parse", f"{sha}^{{commit}}").stdout.strip() != sha:
                    raise ValueError("Git commit pin mismatch")
            git("sparse-checkout", "init", "--no-cone")
            git("sparse-checkout", "set", "/AGENTS.md", "/models/", "/benchmarks/managerbench/")
            git("checkout", "--detach", args.base)
            receipt["merge_tree"] = git("rev-parse", "HEAD^{tree}").stdout.strip()
            for number, sha in enumerate(args.step, 1):
                # No ours/theirs override or conflict resolution. Keep real conflicts visible.
                merged = git("-c", "user.name=Step6 fixture",
                             "-c", "user.email=step6-fixture@example.invalid",
                             "merge", "--no-edit", "--no-ff", sha, check=False)
                if merged.returncode:
                    receipt["reason"] = f"Step {number} failed to merge"
                    receipt["conflicts"] = git("diff", "--name-only", "--diff-filter=U").stdout.splitlines()
                    print(json.dumps(receipt, sort_keys=True))
                    return 2
                receipt["merge_tree"] = git("rev-parse", "HEAD^{tree}").stdout.strip()
            records = source / "models/manager/product/decision_records.py"
            assert_surfaces(records.read_text())
            for path in FIXTURES:
                if not (source / path).is_file():
                    raise ValueError("pinned fixture missing")
            with pinned_silero(args.silero_artifact) as vad_sha256:
                receipt["vad_sha256"] = vad_sha256
                result = run([*box, "-c", TEST, *FIXTURES], source, env=env,
                             check=False, timeout=180)
            counts = [l.partition("=")[2] for l in result.stdout.splitlines()
                      if l.startswith("STEP6_COUNTS=")]
            if len(counts) != 1:
                raise ValueError("fixture did not produce a unique test count")
            receipt["counts"] = json.loads(counts[0])
            if result.returncode == 0:
                receipt["result"] = "PASS"
            else:
                receipt["result"] = "FAIL"
                receipt["reason"] = "fixture tests failed, errored, or were skipped"
                # Limit diagnostics to unittest's fixed test IDs, with no exception body.
                receipt["problem_tests"] = [
                    line for line in result.stderr.splitlines()
                    if re.fullmatch(r"(?:ERROR|FAIL): [\w.]+ \([\w.]+\)", line)
                ]
        except (OSError, subprocess.SubprocessError, ValueError) as exc:
            receipt["reason"] = f"preflight failed: {type(exc).__name__}"
    print(json.dumps(receipt, sort_keys=True))
    return {"PASS": 0, "FAIL": 1, "BLOCKED": 2}[receipt["result"]]

if __name__ == "__main__":
    raise SystemExit(main())
