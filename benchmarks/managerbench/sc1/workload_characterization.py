#!/usr/bin/env python3
"""SC-1 Phase A: workload characterization for multi-agent simulation serving.

Copies the *measurement practice* (not code) of ScaleSim
(arXiv 2601.21473, author-reported, not independently reproduced):
observe sparse agent activation and invocation-distance distributions
before claiming anything about scale.

Generates deterministic activation schedules for four patterns,
N=1000 agents x 200 steps, seed 20261210 (frozen in pre-registration,
anicca-ops #1562 comment-7571309436):

  1. independent    - AgentSociety-style: each agent alternates
                      LLM call -> action execution (random duration).
  2. interaction    - Generative-Agents-style: random-walk on a grid;
                      pairs within a distance threshold trigger a
                      conversation (both agents activate), on top of
                      independent background activity.
  3. diffusion      - BFS information cascade over a social graph;
                      invocation distance = hop count from the seed.
  4. anicca-tick    - our planned society-sim shape: circadian tick
                      schedule, 1 step = 10 minutes, activity
                      concentrated in waking hours with morning and
                      evening peaks.

Outputs per pattern a JSONL receipt (one row per step with the active
agent ids) plus a summary JSON with the frozen metrics:
  - active fraction per step (median, p90)
  - max simultaneous active agents
  - invocation distance distribution (p50, p90), oracle-computed from
    the frozen schedule (distance at step t for agent a = steps until
    a's next activation; 0 while active).

No GPU, no network, stdlib only. Usage:
  python3 workload_characterization.py --out-dir ./out
"""

import argparse
import hashlib
import json
import math
import random
from collections import deque

SEED = 20261210
N_AGENTS = 1000
N_STEPS = 200

# --- pattern parameters (frozen) ---------------------------------------

# independent: after each LLM call an agent executes an action for a
# random number of steps drawn from a geometric distribution.
INDEPENDENT_MEAN_ACTION_STEPS = 4.0  # p = 1/(1+mean) -> ~20% active

# interaction: 800x800 grid random walk (density low enough that
# meetings are sparse); conversation when Chebyshev distance <= 2,
# lasts CONV_STEPS steps for both participants; background activity
# like `independent` at half rate.
GRID = 800
CONV_DISTANCE = 2
CONV_STEPS = 3
INTERACTION_BG_MEAN_ACTION_STEPS = 8.0

# diffusion: preferential-attachment graph, 5 independent cascades
# staggered every 40 steps; an agent activates once per cascade, so
# later cascades re-activate agents (bursty pattern by construction).
DIFFUSION_M = 3
DIFFUSION_SEEDS = 5
DIFFUSION_STAGGER = 40

# anicca-tick: 1 step = 10 minutes. Per-step activation probability is
# a mixture over time of day: sleep trough, morning peak, evening peak.
TICK_MINUTES = 10


def geometric_duration(rng, mean_steps):
    """Number of *busy* steps after an LLM call (>=1)."""
    p = 1.0 / (1.0 + mean_steps)
    n = 1
    while rng.random() > p:
        n += 1
    return n


def gen_independent(rng, n, steps, mean_action=INDEPENDENT_MEAN_ACTION_STEPS):
    next_call = [rng.randrange(0, int(mean_action) + 2) for _ in range(n)]
    schedule = []
    for t in range(steps):
        active = [a for a in range(n) if next_call[a] == t]
        for a in active:
            next_call[a] = t + 1 + geometric_duration(rng, mean_action)
        schedule.append(sorted(active))
    return schedule


def gen_interaction(rng, n, steps):
    # background independent activity at half rate
    schedule = gen_independent(rng, n, steps, INTERACTION_BG_MEAN_ACTION_STEPS)
    pos = [(rng.randrange(GRID), rng.randrange(GRID)) for _ in range(n)]
    busy_until = [0] * n  # in a conversation until this step
    for t in range(steps):
        # random walk
        pos = [
            ((x + rng.choice((-1, 0, 1))) % GRID, (y + rng.choice((-1, 0, 1))) % GRID)
            for (x, y) in pos
        ]
        # fine-grained cells: agents in the same (2*CONV_DISTANCE+1)-wide
        # neighborhood meet. With GRID=200 and n=1000 most cells hold
        # 0-1 agents, so ignition is sparse.
        buckets = {}
        for a, (x, y) in enumerate(pos):
            buckets.setdefault((x // (2 * CONV_DISTANCE + 1), y // (2 * CONV_DISTANCE + 1)), []).append(a)
        active = set(schedule[t])
        for ids in buckets.values():
            free = [a for a in ids if busy_until[a] <= t]
            # pair up free agents in the cell; each pair starts a
            # conversation lasting CONV_STEPS steps
            for i in range(0, len(free) - 1, 2):
                a, b = free[i], free[i + 1]
                busy_until[a] = busy_until[b] = t + CONV_STEPS
                for dt in range(t, min(t + CONV_STEPS, steps)):
                    schedule[dt] = sorted(set(schedule[dt]) | {a, b})
        for a in range(n):
            if busy_until[a] > t:
                active.add(a)
        schedule[t] = sorted(active)
    return schedule


def gen_diffusion(rng, n, steps):
    # preferential attachment graph
    adj = [set() for _ in range(n)]
    targets = [0]
    for a in range(1, n):
        for _ in range(DIFFUSION_M):
            b = rng.choice(targets)
            adj[a].add(b)
            adj[b].add(a)
        targets.extend([a] * DIFFUSION_M)
    adj = [sorted(s) for s in adj]
    hops = [-1] * n  # hop count in the FIRST cascade that reaches the agent
    schedule = [[] for _ in range(steps)]
    seeds = rng.sample(range(n), DIFFUSION_SEEDS)
    for i, s in enumerate(seeds):
        start = i * DIFFUSION_STAGGER
        if start >= steps:
            continue
        # each cascade is independent: an agent activates once per cascade
        seen = {s}
        frontier = [s]
        t = start
        hop = 0
        while frontier and t < steps:
            schedule[t].extend(frontier)
            for a in frontier:
                if hops[a] == -1:
                    hops[a] = hop
            nxt = []
            for a in frontier:
                for b in adj[a]:
                    if b not in seen:
                        seen.add(b)
                        nxt.append(b)
            frontier = nxt
            t += 1
            hop += 1
    for t in range(steps):
        schedule[t] = sorted(set(schedule[t]))
    return schedule, hops


def _time_of_day_prob(step, rng_agent_phase):
    """Activation probability for a step, given the agent's phase shift."""
    minute = (step * TICK_MINUTES + rng_agent_phase) % 1440
    hour = minute / 60.0
    # mixture of gaussians: morning peak 8h, evening peak 21h, day base,
    # sleep trough (1h-6h ~ 0)
    def g(mu, sigma, w):
        d = min(abs(hour - mu), 24 - abs(hour - mu))
        return w * math.exp(-0.5 * (d / sigma) ** 2)
    p = g(8.0, 1.5, 0.30) + g(21.0, 2.0, 0.35) + g(14.0, 4.0, 0.06)
    return p


def gen_anicca_tick(rng, n, steps):
    phases = [rng.randrange(0, 120) for _ in range(n)]  # +-1h routine shift
    schedule = []
    for t in range(steps):
        active = [
            a for a in range(n)
            if rng.random() < _time_of_day_prob(t, phases[a])
        ]
        schedule.append(sorted(active))
    return schedule


# --- metrics ------------------------------------------------------------


def invocation_distances(schedule, n):
    """Oracle distances: for each step t and agent a, steps until a's
    next activation after t (0 if active at t). Agents active at t have
    distance 0 by definition (paper: active agents have distance 0).
    Returns the flat list of distances for agents that are *inactive*
    at t but activate again later (the population the memory manager
    must rank)."""
    dists = []
    for t, active in enumerate(schedule):
        active_set = set(active)
        for a in range(n):
            if a in active_set:
                continue
            # next activation after t
            d = None
            for dt in range(t + 1, len(schedule)):
                if a in future_sets[dt]:
                    d = dt - t
                    break
            if d is not None:
                dists.append(d)
    return dists


def percentile(sorted_vals, q):
    if not sorted_vals:
        return None
    k = (len(sorted_vals) - 1) * q
    f = math.floor(k)
    c = math.ceil(k)
    if f == c:
        return sorted_vals[int(k)]
    return sorted_vals[f] * (c - k) + sorted_vals[c] * (k - f)


def summarize(name, schedule, n, extra=None):
    fractions = [len(s) / n for s in schedule]
    sf = sorted(fractions)
    row = {
        "pattern": name,
        "n_agents": n,
        "n_steps": len(schedule),
        "active_fraction_median": round(percentile(sf, 0.5), 4),
        "active_fraction_p90": round(percentile(sf, 0.9), 4),
        "active_fraction_max": round(max(fractions), 4),
        "max_simultaneous_active": max(len(s) for s in schedule),
    }
    if extra:
        row.update(extra)
    return row, fractions


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default="./out")
    args = ap.parse_args()
    import os

    os.makedirs(args.out_dir, exist_ok=True)

    summaries = []
    for name in ("independent", "interaction", "diffusion", "anicca-tick"):
        rng = random.Random(f"{SEED}:{name}")
        extra = {}
        if name == "independent":
            sched = gen_independent(rng, N_AGENTS, N_STEPS)
        elif name == "interaction":
            sched = gen_interaction(rng, N_AGENTS, N_STEPS)
        elif name == "diffusion":
            sched, hops = gen_diffusion(rng, N_AGENTS, N_STEPS)
            known = [h for h in hops if h >= 0]
            extra["diffusion_agents_reached"] = len(known)
            extra["diffusion_max_hop"] = max(known) if known else None
        else:
            sched = gen_anicca_tick(rng, N_AGENTS, N_STEPS)

        # oracle invocation distances (inactive agents with a future call)
        global future_sets
        future_sets = [set(s) for s in sched]
        dists = invocation_distances(sched, N_AGENTS)
        sd = sorted(dists)
        row, _ = summarize(name, sched, N_AGENTS, extra)
        row["invocation_distance_p50"] = round(percentile(sd, 0.5), 2) if sd else None
        row["invocation_distance_p90"] = round(percentile(sd, 0.9), 2) if sd else None
        summaries.append(row)

        receipt_path = os.path.join(args.out_dir, f"sc1-{name}-schedule.jsonl")
        with open(receipt_path, "w") as f:
            for t, active in enumerate(sched):
                f.write(json.dumps({"step": t, "active": active}) + "\n")
        h = hashlib.sha256(open(receipt_path, "rb").read()).hexdigest()
        row["schedule_sha256"] = h
        print(name, json.dumps(row))

    summary_path = os.path.join(args.out_dir, "sc1-phaseA-summary.json")
    with open(summary_path, "w") as f:
        json.dump({
            "experiment": "SC-1 Phase A workload characterization",
            "seed": SEED,
            "n_agents": N_AGENTS,
            "n_steps": N_STEPS,
            "source": "https://arxiv.org/abs/2601.21473 (author-reported; measurement practice copied, code not copied)",
            "preregistration": "https://github.com/Daisuke134/anicca-ops/issues/1562#issuecomment-7571309436",
            "results": summaries,
        }, f, indent=2)
    print("wrote", summary_path)
