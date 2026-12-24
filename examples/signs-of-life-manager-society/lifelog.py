"""Record one life: run.json, vitals.csv and log.jsonl in runs/<run_id>/.

Standard library only. Every kit uses the same three files so judges (and you)
can read any run the same way:

  run.json    what was run: kit, seed, parameters, start and end time, status
  vitals.csv  one row per tick: `tick` first, then the numbers that show it's alive
  log.jsonl   one JSON object per event: {"tick": ..., "kind": ..., "msg": ..., ...}

Usage:

    from lifelog import RunLog
    with RunLog("creatures", seed=1, params={...}) as log:
        for tick in range(n):
            ...
            log.event(tick, "birth", "c17 was born to c3", parent="c3")
            log.vitals(tick, population=42, plants=1800)
        log.summary(longest_lineage=12)

Rows and events are flushed as they are written, so a run that crashes or is
stopped with Ctrl-C still leaves a complete record up to that tick.
"""
from __future__ import annotations

import csv
import json
import os
import platform
import sys
import time
from datetime import datetime, timezone
from pathlib import Path


def _now() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def _clean(v):
    """Make numbers CSV/JSON friendly (numpy scalars, floats with long tails)."""
    if hasattr(v, "item"):
        v = v.item()
    if isinstance(v, float):
        return round(v, 6)
    return v


class RunLog:
    def __init__(self, kit: str, seed: int | None, params: dict, runs_dir: str | os.PathLike = "runs",
                 run_id: str | None = None, resume: str | os.PathLike | None = None, quiet: bool = False):
        self.quiet = quiet
        self.t0 = time.time()
        self._summary: dict = {}
        if resume:
            self.path = Path(resume)
            self.meta = json.loads((self.path / "run.json").read_text())
            self.meta.setdefault("resumed", []).append(_now())
            self.meta["status"] = "running"
        else:
            stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
            run_id = run_id or f"{stamp}-{kit}-seed{seed}"
            self.path = Path(runs_dir) / run_id
            self.path.mkdir(parents=True, exist_ok=False)
            self.meta = {
                "kit": kit,
                "run_id": run_id,
                "seed": seed,
                "params": params,
                "started": _now(),
                "ended": None,
                "status": "running",
                "ticks": 0,
                "command": " ".join([Path(sys.argv[0]).name] + sys.argv[1:]),
                "python": sys.version.split()[0],
                "platform": platform.platform(terse=True),
            }
        self._write_meta()
        self._vitals_f = open(self.path / "vitals.csv", "a", newline="")
        self._vitals_w = None
        self._columns: list[str] | None = None
        if resume and (self.path / "vitals.csv").stat().st_size > 0:
            with open(self.path / "vitals.csv", newline="") as f:
                self._columns = next(csv.reader(f))
            self._vitals_w = csv.writer(self._vitals_f)
        self._log_f = open(self.path / "log.jsonl", "a")

    # -- recording -------------------------------------------------------
    def vitals(self, tick: int, **values) -> None:
        """Append one row to vitals.csv. The first call fixes the columns."""
        if self._columns is None:
            self._columns = ["tick"] + list(values)
            self._vitals_w = csv.writer(self._vitals_f)
            self._vitals_w.writerow(self._columns)
        row = [tick] + [_clean(values.get(c, "")) for c in self._columns[1:]]
        self._vitals_w.writerow(row)
        self._vitals_f.flush()
        self.meta["ticks"] = max(self.meta.get("ticks", 0), tick + 1)

    def event(self, tick: int, kind: str, msg: str = "", echo: bool = True, **data) -> None:
        """Append one event to log.jsonl and print it."""
        rec = {"tick": tick, "kind": kind, "msg": msg}
        rec.update({k: _clean(v) for k, v in data.items()})
        self._log_f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        self._log_f.flush()
        if echo and not self.quiet:
            print(f"[{tick:>6}] {kind:<10} {msg}", flush=True)

    def summary(self, **values) -> None:
        """Values stored in run.json under "summary" when the run closes."""
        self._summary.update({k: _clean(v) for k, v in values.items()})

    def file(self, name: str) -> Path:
        """Path for any extra file the kit wants to keep with the run."""
        return self.path / name

    # -- lifecycle -------------------------------------------------------
    def close(self, status: str = "finished") -> None:
        if self._vitals_f.closed:
            return
        self.meta["ended"] = _now()
        self.meta["status"] = status
        self.meta["wall_seconds"] = round(self.meta.get("wall_seconds", 0) + time.time() - self.t0, 1)
        if self._summary:
            self.meta.setdefault("summary", {}).update(self._summary)
        self._write_meta()
        self._vitals_f.close()
        self._log_f.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        if exc_type is KeyboardInterrupt:
            self.close("stopped (Ctrl-C)")
            print(f"\nStopped. The run so far is saved in {self.path}")
            return True
        self.close("crashed: " + exc_type.__name__ if exc_type else "finished")
        return False

    def _write_meta(self) -> None:
        tmp = self.path / "run.json.tmp"
        tmp.write_text(json.dumps(self.meta, indent=2, ensure_ascii=False) + "\n")
        tmp.replace(self.path / "run.json")


def latest_run(runs_dir: str | os.PathLike = "runs") -> Path | None:
    """The most recently started run folder, or None."""
    runs = [p for p in Path(runs_dir).glob("*") if (p / "run.json").exists()]
    return max(runs, key=lambda p: p.stat().st_mtime) if runs else None
