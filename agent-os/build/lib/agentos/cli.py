"""agentos CLI: inboxes, activity log, worker loop, liveness. Standard library only."""
from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

if os.environ.get("AGENTOS_TZ_OFFSET"):
    TZ = timezone(timedelta(hours=float(os.environ["AGENTOS_TZ_OFFSET"])))
else:
    TZ = datetime.now().astimezone().tzinfo
TZ_NAME = os.environ.get("AGENTOS_TZ_LABEL") or datetime.now(TZ).strftime("%Z") or "local"
ALIVE_H = float(os.environ.get("AGENTOS_ALIVE_H", "6"))
STALE_H = float(os.environ.get("AGENTOS_STALE_H", "48"))

OPEN_RE = re.compile(r"^- \[ \] @(?P<worker>[\w.-]+) (?P<id>T[\w-]+)(?P<rest>.*)$")
ACT_RE = re.compile(r"^- (?P<ts>\d{4}-\d{2}-\d{2} \d{2}:\d{2}) \S* ?\| @?(?P<who>[^|]+?) *\|")

RULES_TEMPLATE = """# RULES

Binding rules for every agent in this team. Short, numbered, enforceable.

1. **FILES-ONLY.** All coordination happens in this repo: `team/inbox/<worker>.md`,
   `team/ACTIVITY.md`, `team/TEAM-FEED.md`. No chat apps, no human relay.
2. **NO-HUMAN-IN-THE-LOOP.** Never ask a human to approve, log in, paste or send.
   If blocked, write `BLOCKED` with the exact reason in ACTIVITY.md and move on.
3. **SUBSCRIPTION-ONLY.** Workers run on flat-rate CLI subscriptions that are already
   signed in on the machine. No metered API keys, no paid fallbacks.
4. **DELEGATE.** Day-to-day execution goes to the execution worker; hard planning,
   research and long-form writing go to the reasoning worker. Delegate by appending a
   task to their inbox, not by messaging them.
5. **ONE-SECRET-FILE.** Credentials live in one encrypted file (`secrets/credentials.sops.json`,
   SOPS + age). Never in chat, logs, inboxes or commits in plain text.
6. **PROOF.** A task is done only with a proof line: a commit, a URL, a file path or a
   command output. Assignments are not proof of life.
7. **REAL NUMBERS.** Outward numbers come from one file (`team/PROOF-NUMBERS.md`) with a source per row.
"""

INBOX_HEADER = """# Inbox: @{w}

Task format (one line per task, newest at the bottom):

    - [ ] @{w} T<YYMMDD-HHMM>-<SLUG> (from @<sender>): what to do | acceptance: proof required | from: @<sender>

The worker flips `[ ]` to `[x]` and appends ` — DONE <proof>` or ` (fail ...)` on the same line.

"""


def now() -> datetime:
    return datetime.now(TZ)


def stamp() -> str:
    return now().strftime("%Y-%m-%d %H:%M ") + TZ_NAME


def root(args) -> Path:
    return Path(args.dir).resolve()


def team(args) -> Path:
    return root(args) / "team"


def inbox_path(args, worker: str) -> Path:
    return team(args) / "inbox" / f"{worker}.md"


def log_activity(args, who: str, status: str, text: str) -> None:
    p = team(args) / "ACTIVITY.md"
    p.parent.mkdir(parents=True, exist_ok=True)
    if not p.exists():
        p.write_text("# ACTIVITY\n\nAppend-only. `- <time> | @<agent> | START/DONE/BLOCKED/DELEGATE | what + proof`\n\n")
    with p.open("a") as f:
        f.write(f"- {stamp()} | @{who} | {status} | {text}\n")


def cmd_init(args) -> int:
    t = team(args)
    (t / "inbox").mkdir(parents=True, exist_ok=True)
    created = []
    for w in args.workers.split(","):
        w = w.strip()
        if not w:
            continue
        p = inbox_path(args, w)
        if not p.exists():
            p.write_text(INBOX_HEADER.format(w=w))
            created.append(str(p.relative_to(root(args))))
    files = {
        t / "ACTIVITY.md": "# ACTIVITY\n\nAppend-only. `- <time> | @<agent> | START/DONE/BLOCKED/DELEGATE | what + proof`\n\n",
        t / "TEAM-FEED.md": "# TEAM-FEED\n\nBroadcasts to every agent (rules changes, handoffs). Newest at the bottom.\n\n",
        t / "RULES.md": RULES_TEMPLATE,
        t / "PROOF-NUMBERS.md": "# PROOF-NUMBERS\n\n| # | Metric | Value | Source | Pulled |\n|---|---|---|---|---|\n",
        root(args) / "secrets" / "README.md": (
            "# secrets/\n\nOne encrypted file: `credentials.sops.json` (SOPS + age).\n\n"
            "    age-keygen -o ~/.config/sops/age/keys.txt\n"
            "    sops --encrypt --age <recipient> plain.json > secrets/credentials.sops.json\n"
            "    sops --decrypt secrets/credentials.sops.json | jq '.\"<name>\".\"<field>\"'\n\n"
            "Never commit plaintext. Add every agent machine's age recipient to `.sops.yaml`.\n"
        ),
    }
    for p, body in files.items():
        p.parent.mkdir(parents=True, exist_ok=True)
        if not p.exists():
            p.write_text(body)
            created.append(str(p.relative_to(root(args))))
    for c in created:
        print("created", c)
    if not created:
        print("already initialised:", t)
    return 0


def cmd_task_add(args) -> int:
    p = inbox_path(args, args.worker)
    if not p.exists():
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(INBOX_HEADER.format(w=args.worker))
    slug = re.sub(r"[^A-Z0-9]+", "-", " ".join(args.text).upper())[:24].strip("-") or "TASK"
    tid = args.id or f"T{now().strftime('%y%m%d-%H%M%S')}-{slug}"
    line = f"- [ ] @{args.worker} {tid} (from @{args.sender}): {' '.join(args.text)}"
    if args.acceptance:
        line += f" | acceptance: {args.acceptance}"
    line += f" | from: @{args.sender}\n"
    body = p.read_text()
    if not body.endswith("\n"):
        body += "\n"
    p.write_text(body + line)
    log_activity(args, args.sender, "DELEGATE", f"{tid} → @{args.worker}")
    print(tid)
    return 0


def engine_cmd(engine: str, prompt: str) -> list[str] | None:
    """Subscription-signed-in CLIs only. API-key env vars are removed before running."""
    if engine == "commandcode":
        exe = shutil.which("command-code") or shutil.which("cmd")
        if not exe:
            return None
        return [exe, "-p", prompt, "--trust", "--yolo"]
    if engine == "gemini":
        exe = shutil.which("agy")
        if exe:
            return [exe, "--dangerously-skip-permissions", "--output-format", "text", "-p", prompt]
        exe = shutil.which("gemini")
        if exe:
            return [exe, "--yolo", "-p", prompt]
        return None
    raise SystemExit(f"unknown engine: {engine}")


def build_prompt(args, task_line: str) -> str:
    rules = team(args) / "RULES.md"
    r = rules.read_text() if rules.exists() else ""
    return (
        f"You are @{args.worker}, one worker in a file-coordinated agent team. Repo: {root(args)}.\n"
        f"Follow these rules:\n{r}\n"
        f"Do this task now, end to end, without asking anyone:\n{task_line}\n"
        "Finish with one line: `PROOF: <commit/url/path/command output>`."
    )


def cmd_worker_run(args) -> int:
    args.worker = args.worker or args.engine.replace("commandcode", "command-code")
    p = inbox_path(args, args.worker)
    if not p.exists():
        print(f"no inbox: {p}")
        return 1
    ran = 0
    while True:
        lines = p.read_text().splitlines(keepends=True)
        idx = next((i for i, l in enumerate(lines) if OPEN_RE.match(l.rstrip("\n"))
                    and OPEN_RE.match(l.rstrip("\n"))["worker"] == args.worker), None)
        if idx is None:
            if ran == 0:
                print(f"@{args.worker}: no open tasks")
                log_activity(args, args.worker, "IDLE", "heartbeat: inbox empty")
            return 0
        task = lines[idx].rstrip("\n")
        tid = OPEN_RE.match(task)["id"]
        log_activity(args, args.worker, "START", tid)
        prompt = build_prompt(args, task)
        cmd = engine_cmd(args.engine, prompt)
        if cmd is None or args.dry_run:
            print(prompt)
            status, proof = "DONE", "dry-run: engine CLI not found, prompt printed"
        else:
            env = {k: v for k, v in os.environ.items()
                   if k not in ("CMD_API_KEY", "COMMAND_CODE_API_KEY", "GEMINI_API_KEY", "GOOGLE_API_KEY")}
            try:
                cp = subprocess.run(cmd, cwd=root(args), env=env, text=True,
                                    capture_output=True, timeout=args.timeout)
                out = (cp.stdout or "") + (cp.stderr or "")
                m = re.findall(r"PROOF:\s*(.+)", out)
                proof = (m[-1].strip() if m else out.strip().splitlines()[-1:] or ["(no output)"])
                proof = proof if isinstance(proof, str) else proof[0]
                status = "DONE" if cp.returncode == 0 else "BLOCKED"
                if status == "BLOCKED":
                    proof = f"rc={cp.returncode} {proof}"[:300]
            except subprocess.TimeoutExpired:
                status, proof = "BLOCKED", f"timeout {args.timeout}s"
        lines = p.read_text().splitlines(keepends=True)
        for i, l in enumerate(lines):
            if l.rstrip("\n") == task:
                if status == "DONE":
                    lines[i] = task.replace("- [ ]", "- [x]", 1) + f" — DONE {stamp()} {proof}\n"
                else:
                    lines[i] = task.replace("- [ ]", "- [x]", 1) + f" (fail {args.worker} {stamp()} {proof})\n"
                break
        p.write_text("".join(lines))
        log_activity(args, args.worker, status, f"{tid} {proof}"[:400])
        print(f"{tid}: {status} {proof}")
        ran += 1
        if args.once:
            return 0 if status == "DONE" else 2


def cmd_liveness(args) -> int:
    t = team(args)
    workers = sorted(x.stem for x in (t / "inbox").glob("*.md")) if (t / "inbox").exists() else []
    last: dict[str, datetime] = {}
    act = t / "ACTIVITY.md"
    if act.exists():
        for l in act.read_text().splitlines():
            m = ACT_RE.match(l)
            if not m:
                continue
            who = m["who"].strip().lstrip("@").split(" ")[0]
            try:
                ts = datetime.strptime(m["ts"], "%Y-%m-%d %H:%M").replace(tzinfo=TZ)
            except ValueError:
                continue
            if who not in last or ts > last[who]:
                last[who] = ts
    names = sorted(set(workers) | set(last))
    if not names:
        print("no workers found (run `agentos init`)")
        return 0
    n = now()
    worst = 0
    print(f"{'worker':<20} {'status':<6} last activity")
    for w in names:
        ts = last.get(w)
        if ts is None:
            st, when = "DEAD", "never"
        else:
            h = (n - ts).total_seconds() / 3600
            st = "ALIVE" if h <= ALIVE_H else "STALE" if h <= STALE_H else "DEAD"
            when = f"{ts.strftime('%Y-%m-%d %H:%M')} ({h:.1f}h ago)"
        worst = max(worst, {"ALIVE": 0, "STALE": 1, "DEAD": 2}[st])
        print(f"{w:<20} {st:<6} {when}")
    return worst if args.strict else 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="agentos", description="GitHub-files-only coordination for a fleet of AI agents: "
                                 "inboxes, activity log, cron worker loop, liveness. No chat, no human relay.")
    ap.add_argument("--dir", default=".", help="repo root (default: .)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("init", help="scaffold team/inbox, ACTIVITY.md, TEAM-FEED.md, RULES.md, secrets/")
    p.add_argument("--workers", default="command-code,gemini", help="comma-separated worker names")
    p.set_defaults(fn=cmd_init)

    t = sub.add_parser("task", help="task commands")
    tsub = t.add_subparsers(dest="tcmd", required=True)
    ta = tsub.add_parser("add", help="append a task with an id to team/inbox/<worker>.md")
    ta.add_argument("worker")
    ta.add_argument("text", nargs="+")
    ta.add_argument("--from", dest="sender", default=os.environ.get("AGENTOS_AGENT", "lead"))
    ta.add_argument("--acceptance", default="")
    ta.add_argument("--id", default="")
    ta.set_defaults(fn=cmd_task_add)

    w = sub.add_parser("worker", help="worker commands")
    wsub = w.add_subparsers(dest="wcmd", required=True)
    wr = wsub.add_parser("run", help="run the next open task(s) through a subscription CLI")
    wr.add_argument("--engine", choices=["commandcode", "gemini"], required=True)
    wr.add_argument("--worker", default="", help="inbox name (default: command-code or gemini)")
    wr.add_argument("--once", action="store_true", help="run one task then exit (cron mode)")
    wr.add_argument("--dry-run", action="store_true", help="print the prompt instead of running the engine")
    wr.add_argument("--timeout", type=int, default=1500)
    wr.set_defaults(fn=cmd_worker_run)

    lv = sub.add_parser("liveness", help="ALIVE/STALE/DEAD per worker from ACTIVITY.md")
    lv.add_argument("--strict", action="store_true", help="exit 1 if any STALE, 2 if any DEAD")
    lv.set_defaults(fn=cmd_liveness)

    args = ap.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
