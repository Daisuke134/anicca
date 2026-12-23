#!/usr/bin/env python3
"""
live.py: found a town, take your hands off, and let it live.

    python live.py                            # the default life: 96 days (2,304 hours), then it stops
    python live.py --forever                  # until you press Ctrl-C
    python live.py --seed 7 --days 200 --fast
    python live.py --resume runs/<run_id> --days 50          # carry on a saved life
    python live.py --set newcomers=0.3 --set people=12        # change any number in town.Settings

With no key it runs in free mode (scripted minds, no network). Put a key in .env (see .env.example)
and the people's choices and words come from a language model every few hours instead.

Everything that happens is recorded in runs/<run_id>/:
    run.json      what was run (seed, settings, mode, start, end, status)
    vitals.csv    one row per hour: population, customs, trust, inequality, messages, food, ...
    log.jsonl     the events (customs proposed, spreading, abandoned; feuds; arrivals; deaths; ...)
    talk.jsonl    every line anyone said, hour by hour
    town.jsonl    where everyone was and what they were doing, hour by hour (for render.py)
    map.json      the map
    people.json   everyone who ever lived here, with their traits and fate
    customs.csv   every custom: who proposed it, its parent, when it was born and died, its peak
    llm.jsonl     every model prompt and reply (LLM mode only)
    state.pkl     the whole town, so --resume can carry on
"""
from __future__ import annotations

import argparse
import ast
import csv
import json
import math
import pickle
import sys
import time
from pathlib import Path

from lifelog import RunLog
from llm import LLM, LLMConfigError, load_env
from manager_policy import ManagerMind, town_dukkha
from minds import FreeMind, LLMMind
from town import Settings, Town

DEFAULT_SEED = 1
DEFAULT_DAYS = 96
TARGET_CALLS = 120          # LLM mode: sets the default interval (192 hours for 10 founders); a default run makes 110 to 140 calls
HERE = Path(__file__).resolve().parent


def parse_args():
    ap = argparse.ArgumentParser(description="Found a town of agents and record the culture it makes.")
    ap.add_argument("--seed", type=int, default=DEFAULT_SEED, help=f"random seed (default {DEFAULT_SEED})")
    ap.add_argument("--days", type=int, help=f"how many days to live (default {DEFAULT_DAYS})")
    ap.add_argument("--ticks", type=int, help="how many hours to live (instead of --days)")
    ap.add_argument("--forever", action="store_true", help="run until Ctrl-C")
    ap.add_argument("--people", type=int, help="founders (default 10; at most 16, one per house)")
    ap.add_argument("--set", action="append", default=[], metavar="NAME=VALUE",
                    help="override any number in town.Settings, e.g. --set newcomers=0.3")
    ap.add_argument("--fast", action="store_true", help="don't pace the run for reading; go flat out")
    ap.add_argument("--pace", type=float, help="seconds per hour of town time in free mode (default 0.03)")
    ap.add_argument("--llm-every", type=int, metavar="K",
                    help="LLM mode: each person asks the model every K hours (default: founders x hours "
                         f"/ {TARGET_CALLS}, which is 192 for a default run: 110 to 140 calls)")
    ap.add_argument("--free", action="store_true", help="free mode even if a key is set")
    ap.add_argument("--mind", choices=("manager", "free"), default="manager",
                    help="policy mind in non-LLM mode: 'manager' (Anicca simulate-before-acting) or 'free' (starter baseline control)")
    ap.add_argument("--resume", metavar="RUN", help="carry on the life saved in runs/<run_id>")
    ap.add_argument("--runs-dir", default="runs", help="where run folders go (default runs/)")
    ap.add_argument("--name", help="name of the run folder (default: date-time-society-seed)")
    ap.add_argument("--quiet", action="store_true", help="don't print events (they are still logged)")
    return ap.parse_args()


def settings_from(args) -> Settings:
    kw = {}
    if args.people is not None:
        kw["people"] = args.people
    for item in args.set:
        name, _, value = item.partition("=")
        try:
            kw[name.strip()] = ast.literal_eval(value.strip())
        except (ValueError, SyntaxError):
            sys.exit(f"--set {item}: the value must be a number, a tuple like 0.1,0.2, True or False")
    try:
        s = Settings(**kw)
    except TypeError as e:
        sys.exit(f"--set: {e}. The settings are listed in town.py, class Settings.")
    if not 1 <= s.people <= s.max_people:
        sys.exit(f"--people must be between 1 and {s.max_people} (one per house)")
    return s


def save_state(town: Town, path: Path) -> None:
    mind, town.mind = town.mind, None            # the model client is not saved; it is made again on resume
    try:
        tmp = path.with_suffix(".tmp")
        with open(tmp, "wb") as f:
            pickle.dump(town, f, protocol=pickle.HIGHEST_PROTOCOL)
        tmp.replace(path)
    finally:
        town.mind = mind


def save_tables(town: Town, log: RunLog) -> None:
    log.file("people.json").write_text(json.dumps(town.people_table(), indent=1) + "\n")
    rows = town.customs_table()
    with log.file("customs.csv").open("w", newline="") as out:
        sheet = csv.DictWriter(out, fieldnames=list(rows[0]) if rows else ["id"])
        sheet.writeheader()
        for row in rows:
            sheet.writerow(row)


def stamp(town: Town, tick: int) -> str:
    h = tick + town.s.start_hour
    return f"day {h // 24:>3} {h % 24:02d}:00"


def main():
    args = parse_args()
    load_env(HERE / ".env")
    load_env(".env")
    try:
        llm = LLM(provider="none" if args.free else None, env_file=None)
    except LLMConfigError as e:
        sys.exit(f"LLM setup: {e}")

    if args.resume:
        run = Path(args.resume)
        # state.pkl is a pickle: only resume runs you made yourself
        with open(run / "state.pkl", "rb") as f:
            town = pickle.load(f)
        log = RunLog("society", town.seed, {}, resume=run, quiet=True)
        every = log.meta.get("params", {}).get("llm_every") or args.llm_every or 0
        print(f"Resuming {run} at {stamp(town, town.tick)}.")
    else:
        settings = settings_from(args)
        town = None
        every = 0
        log = None
    days = args.days if args.days is not None else (None if args.ticks else DEFAULT_DAYS)
    ticks = args.ticks if args.ticks is not None else days * 24
    if llm.enabled:
        n0 = len(town.living()) if town else settings.people
        every = args.llm_every or every or max(6, math.ceil(n0 * ticks / TARGET_CALLS))
        mind = LLMMind(llm, every)
    elif args.mind == "manager":
        mind = ManagerMind()
    else:
        mind = FreeMind()
        mind.extra_vitals = lambda t: {
            "dukkha_index": town_dukkha(t),
            "manager_stay_quiet": 0,
            "manager_releases": 0,
            "manager_pred_rmse": 0.0,
        }
    if town is None:
        town = Town(args.seed, settings, mind)
        params = settings.as_dict()
        params.update({"mode": "llm" if llm.enabled else args.mind, "provider": llm.provider, "model": llm.model,
                       "llm_every": every if llm.enabled else None,
                       "llm_max_calls": llm.max_calls if llm.enabled else None})
        log = RunLog("society", args.seed, params, runs_dir=args.runs_dir, run_id=args.name, quiet=True)
        log.file("map.json").write_text(json.dumps(town.map_info()) + "\n")
        mind_desc = llm.describe() if llm.enabled else (
            "Manager policy (simulate-before-acting, no network)" if args.mind == "manager" else "free mode (baseline control, no network)"
        )
        print(f"A town of {len(town.living())} people on a {len(town.map_info()['rows'][0])} x "
              f"{len(town.map_info()['rows'])} map, seed {args.seed}. Minds: {mind_desc}"
              + (f", one model turn per person every {every} hours" if llm.enabled else "") + ".")
        print("Hands off from here. Ctrl-C stops it; the run so far is kept.\n")
    else:
        town.mind = mind
    if llm.enabled:
        llm.log_path = log.file("llm.jsonl")
        # people resume their model turns staggered over the interval
        for i, p in enumerate(town.living()):
            p.llm_next = max(p.llm_next, town.tick + (i * every) // max(1, len(town.living())))
    pace = 0.0 if args.fast or llm.enabled else (args.pace if args.pace is not None else 0.03)

    end = None if args.forever else town.tick + ticks
    town_f = open(log.file("town.jsonl"), "a")
    talk_f = open(log.file("talk.jsonl"), "a")
    t0, tick0 = time.time(), town.tick
    status = "finished"
    with log:
        try:
            while end is None or town.tick < end:
                tick = town.tick
                t_start = time.time()
                vit = town.step()
                for t, kind, msg, data in town.events:
                    echo = data.pop("echo", True)
                    log.event(t, kind, msg, echo=False, **data)
                    if echo and not args.quiet:
                        print(f"[{stamp(town, t)}] {kind:<9} {msg}", flush=True)
                town.events.clear()
                town_f.write(json.dumps(town.last, separators=(",", ":")) + "\n")
                for rec in town.said:
                    talk_f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                log.vitals(tick, **vit)
                if town.tick % 240 == 0:
                    town_f.flush()
                    talk_f.flush()
                    save_state(town, log.file("state.pkl"))
                    save_tables(town, log)
                if pace:
                    time.sleep(max(0.0, pace - (time.time() - t_start)))
        finally:
            town_f.close()
            talk_f.close()
            save_state(town, log.file("state.pkl"))
            save_tables(town, log)
            living = town.living()
            alive = [c for c in town.customs.values() if c.alive]
            log.summary(ticks=town.tick, days=town.tick // 24, population=len(living),
                        customs_alive=len(alive), customs_ever=len(town.customs),
                        feuds_now=len(town.feuds), llm_calls=llm.calls if llm.enabled else 0,
                        llm_failures=llm.failures if llm.enabled else 0, **town.totals)
    secs = time.time() - t0
    living = town.living()
    alive = [c for c in town.customs.values() if c.alive]
    top = max(alive, key=lambda c: len(town.holders(c)), default=None)
    print(f"\n{(town.tick - tick0) // 24} days in {secs:.0f} s. At the end: {len(living)} people, "
          f"{len(alive)} living customs of {len(town.customs)} ever proposed"
          + (f"; most kept: '{top.text}' ({len(town.holders(top))} of {len(living)})" if top else "") + ".")
    if llm.enabled:
        print(f"Model calls: {llm.calls} ({llm.failures} without a usable reply); prompts and replies in llm.jsonl.")
    print(f"The run is saved in {log.path}")
    print(f"Render it:  python render.py {log.path}")


if __name__ == "__main__":
    main()
