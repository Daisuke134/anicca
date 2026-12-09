#!/usr/bin/env python3
"""Twin-2K-500 input ablation (anicca-ops #1753, pre-registered BEFORE any score was seen:
anicca-ops #1562 comment 7563914805, 2026-12-10 ~04:56 JST).

Frozen pre-registration (binding):
  DATA: same frozen sample as RESULTS.md section 6 = 200 people x 108 wave-4 categorical
    targets, seed 20261208, sample SHA-256 fad72023844ac11bf4de97f735dc129f1e3b7d9d5c93d71cc0840d71d4cf36dc
    (this script asserts the hash before running).
  MODEL: openai/gpt-4.1-nano, temperature 0, one run, no tuning.
  ARMS (same one-call-per-person-per-arm form as the section 7 swap harness; all targets
    answered in one JSON object per call):
    FULL       = S1 profile + S2 past answers
    NO-HIST    = S1 only
    NO-ATTR    = S2 only
    NO-PERSONA = neither (reference arm)
  Input definitions (frozen here, before scoring):
    S1 profile = the section 6 LONG persona block verbatim: demographics (QID11..QID24
      answers) + all 44 Big Five rows (QID25), from wave1_3_response_label.csv.
    S2 past answers = every other non-null wave1-3 answer to a categorical column
      (MC SAVR/SAHR or Matrix), in CSV column order, excluding the S1 columns. This
      includes the person's wave1-3 answers to the same questions as the wave-4 targets
      (earlier-wave answers are past answers by definition).
    "Situation" inputs (time/location/environment signals) do not exist in Twin-2K;
    not measurable here (registered as a known gap in the pre-registration).
  SCORING: MAD accuracy per cell: MC columns exact match (1/0); Matrix (Likert) columns
    1 - |pred-real| / (n_options-1). Mean over cells valid (parsed) in ALL four arms
    (common cells only). 95% CI: participant bootstrap, 1000 resamples, seed 20261208.
  PRIMARY CONTRASTS (pre-specified): FULL-NO-HIST, FULL-NO-ATTR, FULL-NO-PERSONA.
    All reported without selection; a loss or zero difference is published as-is.
  FORECAST (written before scores): drops are small, point estimate |delta| <= 0.03;
    a forecast miss is declared if any contrast's 95% CI lower bound of the drop > 0.05.
  COST CAP: $20 OpenRouter key-usage delta; stop launching new calls at $19.5 reported
    in-call cost and report partial results.

Usage:
  python3 twin2k500_ablation.py --check-sample   # assert frozen sample hash
  python3 twin2k500_ablation.py --run            # resumable chunked run, writes out_ablation/
  python3 twin2k500_ablation.py --score-only     # rescore from out_ablation/raw_predictions.json
"""
import json, os, sys, time
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import twin2k500_demo as D

D.COST_CAP = 20.0  # pre-registered ablation cap (module-level, read by call_model)
OUT_ABL = os.path.join(D.DATA, "out_ablation")
ARMS = ("FULL", "NO-HIST", "NO-ATTR", "NO-PERSONA")
SAMPLE_SHA = "fad72023844ac11bf4de97f735dc129f1e3b7d9d5c93d71cc0840d71d4cf36dc"
BOOT = 1000


def s2_block(pid, col2entry, demo_qids, bfi_cols, w13):
    s1_cols = set(demo_qids) | set(bfi_cols)
    r = w13[pid]
    lines = []
    for col in r.keys():
        if col == "pid" or col in s1_cols:
            continue
        e = col2entry.get(col)
        if not e or not D.is_categorical(col, e):
            continue
        v = r.get(col)
        if not D.nonnull(v):
            continue
        lines.append(f"Q: {D.question_text(col, e)}\nA: {v.strip()}")
    return "\n".join(lines)


def build_prompt(pid, arm, targets, demo_qids, bfi_cols, w13, w4, col2entry):
    parts = []
    if arm in ("FULL", "NO-HIST"):
        parts.append(D.persona_block(pid, "LONG", demo_qids, bfi_cols, w13, col2entry))
    if arm in ("FULL", "NO-ATTR"):
        parts.append(s2_block(pid, col2entry, demo_qids, bfi_cols, w13))
    background = "\n".join(p for p in parts if p) or "(none provided)"
    return (f"Respondent background (their own answers in earlier survey waves):\n"
            f"{background}\n\n"
            f"Now answer these new questions as this person:\n"
            f"{D.targets_block(pid, targets, col2entry, w4)}")


def cell_score(col, pred, real, col2entry):
    e = col2entry[col]
    n_opt = len(D.options_for(col, e))
    if e["QuestionType"] == "MC":
        return float(pred == real)
    if n_opt <= 1:
        return None
    return 1.0 - abs(pred - real) / (n_opt - 1)


def score(raw, pids, targets, col2entry, w4):
    # per-cell scores per arm, on cells with a scorable real label
    cells = {a: {} for a in ARMS}  # arm -> {(pid,col): score}
    parse_fail = {a: 0 for a in ARMS}
    for pid in pids:
        for col in targets:
            real_raw = w4[pid].get(col)
            if not D.nonnull(real_raw):
                continue
            opts = D.options_for(col, col2entry[col])
            real = D.label_to_pos(real_raw, opts)
            if real is None:
                continue
            for a in ARMS:
                pred = ((raw.get(pid) or {}).get(a) or {}).get(col)
                if pred is None:
                    parse_fail[a] += 1
                    continue
                s = cell_score(col, pred, real, col2entry)
                if s is not None:
                    cells[a][(pid, col)] = s
    # common cells across all four arms
    common = set(cells["FULL"])
    for a in ARMS[1:]:
        common &= set(cells[a])
    common = sorted(common)
    # per-person means on common cells
    per_person = {}
    for a in ARMS:
        agg = {}
        for (pid, col) in common:
            m, n = agg.get(pid, (0.0, 0))
            agg[pid] = (m + cells[a][(pid, col)], n + 1)
        per_person[a] = {pid: m / n for pid, (m, n) in agg.items()}
    common_pids = [p for p in pids if all(p in per_person[a] for a in ARMS)]

    def boot_contrast(a, b):
        va = [per_person[a][p] for p in common_pids]
        vb = [per_person[b][p] for p in common_pids]
        return D.bootstrap_diff(va, vb, seed=D.SAMPLE_SEED)  # uses module BOOT

    D.BOOT = BOOT  # pre-registered 1,000 resamples for this ablation
    out = {
        "metric": "MAD accuracy (MC exact; Matrix 1-|d|/(K-1)); common cells only",
        "n_people": len(common_pids),
        "n_common_cells": len(common),
        "parse_failures": parse_fail,
        "pooled_acc": {a: round(sum(cells[a][c] for c in common) / max(1, len(common)), 6) for a in ARMS},
        "per_person_mean": {a: round(sum(per_person[a].values()) / max(1, len(per_person[a])), 6) for a in ARMS},
        "contrasts": {
            "FULL_minus_NO-HIST": boot_contrast("FULL", "NO-HIST"),
            "FULL_minus_NO-ATTR": boot_contrast("FULL", "NO-ATTR"),
            "FULL_minus_NO-PERSONA": boot_contrast("FULL", "NO-PERSONA"),
        },
        "bootstrap": {"resamples": BOOT, "seed": D.SAMPLE_SEED, "unit": "participant"},
    }
    return out


def main():
    entries, col2entry, demo_qids, bfi_cols, w13, w4 = D.load()
    pids = D.sample_pids(w4)
    got = D.sample_hash(pids)
    if "--check-sample" in sys.argv:
        print(f"sample sha256 {got} match={got == SAMPLE_SHA}")
        sys.exit(0 if got == SAMPLE_SHA else 1)
    assert got == SAMPLE_SHA, f"frozen sample mismatch: {got}"
    # same fixed target rule as the section 6 run
    targets = []
    for col in w4[pids[0]].keys():
        if col == "pid":
            continue
        e = col2entry.get(col)
        if not e or D.is_categorical(col, e) is False:
            continue
        vals = {w4[p].get(col) for p in pids if D.nonnull(w4[p].get(col))}
        if len(vals) >= 2:
            targets.append(col)
    targets.sort(key=lambda c: (c.split("_")[0], int(c.split("_")[1]) if "_" in c and c.split("_")[1].isdigit() else 0))
    os.makedirs(OUT_ABL, exist_ok=True)
    raw_path = f"{OUT_ABL}/raw_predictions.json"
    if "--score-only" in sys.argv:
        with open(raw_path) as fh:
            raw = json.load(fh)["predictions"]
        out = score(raw, pids, targets, col2entry, w4)
        with open(f"{OUT_ABL}/results.json", "w") as fh:
            json.dump(out, fh, indent=2)
        print(json.dumps(out, indent=2)[:3000])
        return
    key = D.read_key()
    before = D.usage_now(key)
    print(f"usage before: {before}", flush=True)
    deadline = time.time() + D.MAX_SECONDS
    budget = {"spent": 0.0}
    raw, errors, done = {}, [], set()
    if os.path.exists(raw_path):
        try:
            with open(raw_path) as fh:
                prev = json.load(fh)
            raw = prev.get("predictions") or {}
            errors = prev.get("errors") or []
            budget["spent"] = float(prev.get("spent_usd") or 0.0)
            before = prev.get("usage_before") or before
            done = {(p, a) for p, d in raw.items() for a, o in d.items() if o}
            print(f"resuming: {len(done)} jobs done, spent ${budget['spent']:.3f}", flush=True)
        except Exception as e:
            print(f"checkpoint unreadable, fresh start: {e}", flush=True)
    jobs = [(pid, arm) for pid in pids for arm in ARMS if (pid, arm) not in done]
    print(f"calls planned: {len(jobs)} (this chunk <= {D.MAX_SECONDS}s)", flush=True)

    def work(job):
        pid, arm = job
        prompt = build_prompt(pid, arm, targets, demo_qids, bfi_cols, w13, w4, col2entry)
        r = D.call_model(key, prompt, budget, deadline)
        out = {}
        if "content" in r:
            obj = D.parse_answers(r["content"])
            if obj:
                for col, v in obj.items():
                    try:
                        iv = int(v)
                    except (TypeError, ValueError):
                        continue
                    if col in col2entry and 1 <= iv <= len(D.options_for(col, col2entry[col])):
                        out[col] = iv
        return pid, arm, out, r

    with ThreadPoolExecutor(D.WORKERS) as ex:
        for i, (pid, arm, out, r) in enumerate(ex.map(work, jobs)):
            if out:
                raw.setdefault(pid, {})[arm] = out
            if "error" in r and r["error"] != "chunk_deadline":
                errors.append({"pid": pid, "arm": arm, "error": r["error"]})
            if (i + 1) % 50 == 0:
                print(f"{i+1}/{len(jobs)} spent=${budget['spent']:.3f} errors={len(errors)}", flush=True)
    after = D.usage_now(key)
    finished = sum(1 for d in raw.values() for o in d.values() if o)
    with open(raw_path, "w") as fh:
        json.dump({"model": D.MODEL, "seed": D.SAMPLE_SEED, "spent_usd": budget["spent"],
                   "usage_before": before, "usage_after": after, "errors": errors,
                   "n_targets": len(targets), "targets": targets, "arms": list(ARMS),
                   "finished_jobs": finished, "predictions": raw}, fh)
    print(f"chunk done: {finished}/{len(pids)*len(ARMS)} jobs; spent ${budget['spent']:.3f}; errors {len(errors)}; usage after: {after}", flush=True)
    if finished < len(pids) * len(ARMS):
        print("INCOMPLETE: re-run --run to continue", flush=True)


if __name__ == "__main__":
    main()
