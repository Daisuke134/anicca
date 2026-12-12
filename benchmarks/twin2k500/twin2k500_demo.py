#!/usr/bin/env python3
"""Twin-2K-500 first runnable demo: (A) individual twin, (B) twin panel, Test D (depth).

Pre-registered (binding):
  - anicca-ops #1562 comment 7499754051 and #1587 comment 7499754319 (build plan A+B, forecasts, pass rules)
  - anicca-ops #1587 comment 7499869887 (Test D: short vs long interview)
Data: HF LLM-Digital-Twin/Twin-2K-500 (cc-by-4.0), local CSV copies.
One run, no tuning on the scored set. Model/prompt fixed here. Cost cap $3.00 (shared key):
the run stops launching new calls when the summed reported call cost reaches $2.80.

Fixed rules (no score peeking):
  SAMPLE: seed 20261208, shuffle pids of wave4_response_label.csv, take 200, sorted.
  TARGETS: wave-4 columns that are categorical (MC SAVR/SAHR, or Matrix Likert rows)
    with >=2 distinct non-null labels among the 200; Slider/TE excluded. A person is
    scored only on items they actually answered in wave 4 (non-null). Between-subject
    items are asked with the condition text of the column the person answered.
  PANEL: first 20 pricing columns (parent QID in the 'Product Preferences - Pricing'
    block), ordered by numeric suffix.
  ARMS (one LLM call per person per arm, all targets in one JSON answer):
    DEMO  = demographics (QID11..QID24) answers only
    SHORT = DEMO + Big Five rows 1-5 (QID25 rows in catalog order)
    LONG  = DEMO + Big Five rows 1-44 (QID25 all rows; 'about 40 items')
  MODEL: openai/gpt-4.1-nano, temperature 0, seed 20261208, max_tokens 2000.
    (gpt-4.1-mini estimate exceeded the $3 cap at zero margin; nano chosen before any
    score was seen. Published GPT-4.1-mini results are cited as unverified context only,
    not reused: the published imputed file does not cover the wave-4 targets.)
  BASELINES: population-mode (per target, mode of the 200 real answers); the person's
    own wave1-3 answer to the same column (= test-retest ceiling).
  PASS RULES (frozen):
    'twin beats demographics-only': paired per-person difference LONG-DEMO, 95%
      bootstrap CI (10k resamples, seed 20261208) entirely above 0. Else 'not shown'.
    'depth helps': paired LONG-SHORT CI excludes 0 AND mean >= +2 points. Else 'not shown'.

Usage:
  python3 twin2k500_demo.py --emit-sample            # print the 200 pids (sorted)
  python3 twin2k500_demo.py --check-sample SHA256    # assert sample hash matches
  python3 twin2k500_demo.py --run                    # full run (API calls, writes out/)
  python3 twin2k500_demo.py --score-only             # rescore from out/raw_predictions.json
"""
import csv, hashlib, json, os, random, sys, time, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor

DATA = os.environ.get("T2K_DIR", "/tmp/t2k")
OUT = os.path.join(DATA, "out")
SAMPLE_SEED = 20261208
N_PEOPLE = 200
MODEL = "openai/gpt-4.1-nano"
MAX_TOKENS = 2000
COST_CAP = 2.80
WORKERS = 8
BOOT = 10000
# Resumable chunked execution (sandbox kills detached processes): each --run invocation
# works at most MAX_SECONDS, checkpoints raw_predictions.json, and skips finished jobs.
MAX_SECONDS = int(os.environ.get("T2K_MAX_SECONDS", "100"))
KEY_PATH = os.environ.get("OPENROUTER_KEY_PATH",
                          "/home/sandbox/.vault/openrouter-shared-key-capafy-agents-company-62e87d/password")

# ---------- data ----------
def load():
    with open(f"{DATA}/question_catalog.json") as fh:
        entries = json.load(fh)
    col2entry, demo_qids, bfi_cols = {}, [], []
    for e in entries:
        for c in e.get("csv_columns") or []:
            col2entry[c] = e
        if e["BlockName"].strip() == "Demographics":
            demo_qids.append(e["QuestionID"])
        if e["QuestionID"] == "QID25":
            bfi_cols = list(e.get("csv_columns") or [])
    w13, w4 = {}, {}
    with open(f"{DATA}/wave1_3_response_label.csv") as fh:
        for row in csv.DictReader(fh):
            w13[row["pid"]] = row
    with open(f"{DATA}/wave4_response_label.csv") as fh:
        for row in csv.DictReader(fh):
            w4[row["pid"]] = row
    return entries, col2entry, demo_qids, bfi_cols, w13, w4

def is_categorical(col, entry):
    if entry["QuestionType"] == "MC":
        return (entry.get("Settings") or {}).get("Selector") in ("SAVR", "SAHR")
    if entry["QuestionType"] == "Matrix":
        return True
    return False

def options_for(col, entry):
    if entry["QuestionType"] == "MC":
        return list(entry.get("Options") or [])
    return list(entry.get("Columns") or [])

def question_text(col, entry):
    t = (entry.get("QuestionText") or "").strip()
    if entry["QuestionType"] == "Matrix":
        suffix = col.split("_")[-1]
        rows, rids = entry.get("Rows") or [], entry.get("RowsID") or []
        label = None
        for i, rid in enumerate(rids):
            if str(rid) == suffix and i < len(rows):
                label = rows[i]; break
        if label is None and rows:
            csv_cols = entry.get("csv_columns") or []
            if col in csv_cols:
                idx = csv_cols.index(col)
                if idx < len(rows):
                    label = rows[idx]
            if label is None and suffix.isdigit():
                idx = int(suffix) - 1
                if 0 <= idx < len(rows):
                    label = rows[idx]
        if label:
            t = f"{t} - {label}" if t else label
    return " ".join(t.split())

def sample_pids(w4):
    pids = sorted(w4.keys(), key=int)
    rng = random.Random(SAMPLE_SEED)
    rng.shuffle(pids)
    return sorted(pids[:N_PEOPLE], key=int)

def sample_hash(pids):
    return hashlib.sha256(",".join(pids).encode()).hexdigest()

def nonnull(v):
    return v is not None and str(v).strip() not in ("", "nan", "NaN")

# ---------- prompt ----------
def persona_block(pid, arm, demo_qids, bfi_cols, w13, col2entry):
    r = w13[pid]
    lines = []
    for q in demo_qids:
        if nonnull(r.get(q)):
            lines.append(f"Q: {question_text(q, col2entry[q])}\nA: {r[q].strip()}")
    if arm in ("SHORT", "LONG"):
        take = bfi_cols[:5] if arm == "SHORT" else bfi_cols
        for c in take:
            if nonnull(r.get(c)):
                lines.append(f"Q: {question_text(c, col2entry[c])}\nA: {r[c].strip()}")
    return "\n".join(lines)

def targets_block(pid, targets, col2entry, w4):
    parts = []
    for col in targets:
        if not nonnull(w4[pid].get(col)):
            continue
        opts = options_for(col, col2entry[col])
        optxt = " | ".join(f"{i+1}={o}" for i, o in enumerate(opts))
        parts.append(f"[{col}] {question_text(col, col2entry[col])}\n{optxt}")
    return "\n".join(parts)

SYSTEM = ("You simulate one specific survey respondent. Answer every question as THIS person "
          "would, not as a typical person. Reply with one JSON object mapping each [QID] to the "
          "chosen option number (integer). No explanations, no other text.")

def build_prompt(pid, arm, targets, demo_qids, bfi_cols, w13, w4, col2entry):
    return (f"Respondent background (their own answers in earlier survey waves):\n"
            f"{persona_block(pid, arm, demo_qids, bfi_cols, w13, col2entry)}\n\n"
            f"Now answer these new questions as this person:\n{targets_block(pid, targets, col2entry, w4)}")

# ---------- API ----------
def read_key():
    with open(KEY_PATH) as fh:
        return fh.read().strip()

def usage_now(key):
    try:
        req = urllib.request.Request("https://openrouter.ai/api/v1/key",
                                     headers={"Authorization": f"Bearer {key}"})
        with urllib.request.urlopen(req, timeout=30) as r:
            d = json.loads(r.read())["data"]
            return {"usage": d.get("usage"), "limit": d.get("limit")}
    except Exception as e:
        return {"error": str(e)}

def call_model(key, prompt, budget, deadline):
    body = {"model": MODEL, "temperature": 0, "seed": SAMPLE_SEED, "max_tokens": MAX_TOKENS,
            "usage": {"include": True},
            "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt}]}
    data = json.dumps(body).encode()
    for attempt in range(3):
        if budget["spent"] >= COST_CAP:
            return {"error": "cost_cap", "cost": 0.0}
        if time.time() > deadline and attempt == 0:
            return {"error": "chunk_deadline", "cost": 0.0}
        req = urllib.request.Request("https://openrouter.ai/api/v1/chat/completions", data=data,
                                     headers={"Authorization": f"Bearer {key}",
                                              "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                d = json.loads(r.read())
            cost = float(((d.get("usage") or {}).get("cost")) or 0.0)
            budget["spent"] += cost
            content = d["choices"][0]["message"]["content"]
            return {"content": content, "cost": cost,
                    "usage": {k: (d.get("usage") or {}).get(k) for k in ("prompt_tokens", "completion_tokens")}}
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504) and attempt < 2:
                time.sleep(5 * (attempt + 1)); continue
            return {"error": f"http_{e.code}", "cost": 0.0}
        except Exception as e:
            if attempt < 2:
                time.sleep(5 * (attempt + 1)); continue
            return {"error": f"{type(e).__name__}: {e}", "cost": 0.0}

def parse_answers(content):
    s = content.strip()
    if s.startswith("```"):
        s = s.strip("`")
        if s.startswith("json"):
            s = s[4:]
    try:
        obj, _ = json.JSONDecoder().raw_decode(s.strip())
        return obj if isinstance(obj, dict) else None
    except Exception:
        return None

# ---------- scoring ----------
def label_to_pos(label, opts):
    norm = " ".join(str(label).split()).lower()
    for i, o in enumerate(opts):
        if " ".join(str(o).split()).lower() == norm:
            return i + 1
    return None

def wilson(k, n, z=1.959964):
    if n == 0:
        return (0.0, 0.0, 0.0)
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / den
    return (p, max(0.0, c - h), min(1.0, c + h))

def bootstrap_diff(a, b, seed=SAMPLE_SEED):
    rng = random.Random(seed)
    n = len(a)
    diffs = []
    for _ in range(BOOT):
        idx = [rng.randrange(n) for _ in range(n)]
        diffs.append(sum(a[i] - b[i] for i in idx) / n)
    diffs.sort()
    return (sum(a[i] - b[i] for i in range(n)) / n,
            diffs[int(0.025 * BOOT)], diffs[int(0.975 * BOOT)])

def score(raw, pids, targets, col2entry, w13, w4):
    arms = ("DEMO", "SHORT", "LONG")
    # Only (pid, arm) jobs that actually ran are scored. Unrun jobs are excluded
    # entirely (never counted as failures); a run job missing a column is a parse failure.
    ran = {pid: {a for a, o in (raw.get(pid) or {}).items() if o} for pid in pids}
    per_person = {a: {} for a in arms}
    pooled = {a: [0, 0] for a in arms}  # [matches, scored]
    parse_fail = {a: 0 for a in arms}
    unscorable = 0
    ceil_match = ceil_n = 0
    mode_match = mode_n = 0
    for pid in pids:
        for col in targets:
            real_raw = w4[pid].get(col)
            if not nonnull(real_raw):
                continue
            opts = options_for(col, col2entry[col])
            real = label_to_pos(real_raw, opts)
            if real is None:
                unscorable += 1
                continue
            # ceiling: own wave1-3 answer to the same column
            prev = w13[pid].get(col)
            if nonnull(prev):
                pv = label_to_pos(prev, opts)
                if pv is not None:
                    ceil_n += 1
                    ceil_match += int(pv == real)
            # population mode computed below per column; placeholder here
            for a in arms:
                if a not in ran[pid]:
                    continue
                pred = ((raw.get(pid) or {}).get(a) or {}).get(col)
                ok = (pred == real)
                if pred is None:
                    parse_fail[a] += 1
                pooled[a][0] += int(ok)
                pooled[a][1] += 1
                pp = per_person[a].setdefault(pid, [0, 0])
                pp[0] += int(ok); pp[1] += 1
        # end cols
    # population mode per column, then accuracy of that rule
    for col in targets:
        opts = options_for(col, col2entry[col])
        votes = {}
        for pid in pids:
            v = w4[pid].get(col)
            if nonnull(v):
                p = label_to_pos(v, opts)
                if p is not None:
                    votes[p] = votes.get(p, 0) + 1
        if not votes:
            continue
        mode = max(votes, key=votes.get)
        for pid in pids:
            v = w4[pid].get(col)
            if nonnull(v):
                p = label_to_pos(v, opts)
                if p is not None:
                    mode_n += 1
                    mode_match += int(p == mode)
    rates = {a: {pid: m / n for pid, (m, n) in per_person[a].items() if n} for a in arms}
    def vec(a, keep):
        return [rates[a][pid] for pid in keep]
    common_ld = [p for p in pids if p in rates["LONG"] and p in rates["DEMO"]]
    common_ls = [p for p in pids if p in rates["LONG"] and p in rates["SHORT"]]
    common_lm = [p for p in pids if p in rates["LONG"]]
    mode_rate = mode_match / mode_n if mode_n else 0.0
    out = {"unscorable_real_labels": unscorable, "parse_failures": parse_fail,
           "n_persons_scored": {a: len(rates[a]) for a in arms},
           "pooled": {a: {"acc": wilson(*pooled[a])[0], "wilson95": wilson(*pooled[a])[1:],
                          "n_items": pooled[a][1]} for a in arms},
           "per_person_mean": {a: (sum(rates[a].values()) / max(1, len(rates[a]))) for a in arms},
           "ceiling_test_retest": {"acc": wilson(ceil_match, ceil_n)[0], "n_items": ceil_n},
           "population_mode": {"acc": wilson(mode_match, mode_n)[0], "n_items": mode_n},
           "paired": {"LONG_minus_DEMO": bootstrap_diff(vec("LONG", common_ld), vec("DEMO", common_ld)),
                      "LONG_minus_SHORT": bootstrap_diff(vec("LONG", common_ls), vec("SHORT", common_ls)),
                      "LONG_minus_MODE": bootstrap_diff(vec("LONG", common_lm), [mode_rate] * len(common_lm)),
                      "n_pairs": {"LONG_DEMO": len(common_ld), "LONG_SHORT": len(common_ls)}}}
    return out, rates

def panel(raw, pids, panel_cols, col2entry, w4):
    ran_long = {pid for pid in pids if (raw.get(pid) or {}).get("LONG")}
    qs = []
    for col in panel_cols:
        opts = options_for(col, col2entry[col])
        n_opt = len(opts)
        real = [0] * n_opt; twin = [0] * n_opt; n = 0
        for pid in pids:
            if pid not in ran_long:
                continue  # twin and real shares computed over the same people
            v = w4[pid].get(col)
            if not nonnull(v):
                continue
            rp = label_to_pos(v, opts)
            if rp is None:
                continue
            n += 1
            real[rp - 1] += 1
            tp = ((raw.get(pid) or {}).get("LONG") or {}).get(col)
            if isinstance(tp, int) and 1 <= tp <= n_opt:
                twin[tp - 1] += 1
        if n == 0:
            continue
        rs = [x / n for x in real]; ts = [x / n for x in twin]
        mae = sum(abs(a - b) for a, b in zip(rs, ts)) / n_opt * 100
        rv = sum(p * (1 - p) for p in rs) / n_opt
        tv = sum(p * (1 - p) for p in ts) / n_opt
        qs.append({"col": col, "n": n, "mae_pts": round(mae, 3),
                   "var_ratio": (round(tv / rv, 4) if rv > 0 else None)})
    if not qs:
        return {"questions": []}
    return {"questions": qs,
            "mean_mae_pts": round(sum(q["mae_pts"] for q in qs) / len(qs), 3),
            "frac_mae_gt5": round(sum(q["mae_pts"] > 5 for q in qs) / len(qs), 3),
            "mean_var_ratio": round(sum(q["var_ratio"] for q in qs if q["var_ratio"] is not None) /
                                    max(1, sum(q["var_ratio"] is not None for q in qs)), 4)}

# ---------- main ----------
def main():
    entries, col2entry, demo_qids, bfi_cols, w13, w4 = load()
    pids = sample_pids(w4)
    if "--emit-sample" in sys.argv:
        print("\n".join(pids)); return
    if "--check-sample" in sys.argv:
        want = sys.argv[sys.argv.index("--check-sample") + 1]
        got = sample_hash(pids)
        print(f"sample sha256 {got} match={got == want}")
        sys.exit(0 if got == want else 1)
    # fixed target rule
    targets = []
    for col in w4[pids[0]].keys():
        if col == "pid":
            continue
        e = col2entry.get(col)
        if not e or not is_categorical(col, e):
            continue
        vals = {w4[p].get(col) for p in pids if nonnull(w4[p].get(col))}
        if len(vals) >= 2:
            targets.append(col)
    targets.sort(key=lambda c: (c.split("_")[0], int(c.split("_")[1]) if "_" in c and c.split("_")[1].isdigit() else 0))
    panel_cols = [c for c in targets
                  if col2entry[c]["BlockName"].strip() == "Product Preferences - Pricing"][:20]
    os.makedirs(OUT, exist_ok=True)
    raw_path = f"{OUT}/raw_predictions.json"
    if "--score-only" in sys.argv:
        with open(raw_path) as fh:
            raw = json.load(fh)["predictions"]
    else:
        key = read_key()
        before = usage_now(key)
        deadline = time.time() + MAX_SECONDS
        budget = {"spent": 0.0}
        raw, errors = {}, []
        done_pairs = set()
        if os.path.exists(raw_path):  # resume from checkpoint
            try:
                with open(raw_path) as fh:
                    prev = json.load(fh)
                raw = prev.get("predictions") or {}
                errors = prev.get("errors") or []
                budget["spent"] = float(prev.get("spent_usd") or 0.0)
                before = prev.get("usage_before") or before
                done_pairs = {(p, a) for p, d in raw.items() for a, o in d.items() if o}
                print(f"resuming: {len(done_pairs)} jobs done, spent so far ${budget['spent']:.3f}")
            except Exception as e:
                print(f"checkpoint unreadable, starting fresh: {e}")
        jobs = [(pid, arm) for pid in pids for arm in ("DEMO", "SHORT", "LONG")
                if (pid, arm) not in done_pairs]
        print(f"calls planned: {len(jobs)} (this chunk <= {MAX_SECONDS}s); usage before: {before}")
        def work(job):
            pid, arm = job
            prompt = build_prompt(pid, arm, targets, demo_qids, bfi_cols, w13, w4, col2entry)
            r = call_model(key, prompt, budget, deadline)
            out = {}
            if "content" in r:
                obj = parse_answers(r["content"])
                if obj:
                    for col, v in obj.items():
                        try:
                            iv = int(v)
                        except (TypeError, ValueError):
                            continue
                        if col in col2entry and 1 <= iv <= len(options_for(col, col2entry[col])):
                            out[col] = iv
            return pid, arm, out, r
        with ThreadPoolExecutor(WORKERS) as ex:
            for i, (pid, arm, out, r) in enumerate(ex.map(work, jobs)):
                if out:
                    raw.setdefault(pid, {})[arm] = out
                if "error" in r and r["error"] not in ("chunk_deadline",):
                    errors.append({"pid": pid, "arm": arm, "error": r["error"]})
                if (i + 1) % 50 == 0:
                    print(f"{i+1}/{len(jobs)} spent=${budget['spent']:.3f} errors={len(errors)}", flush=True)
        after = usage_now(key)
        finished = sum(1 for d in raw.values() for o in d.values() if o)
        with open(raw_path, "w") as fh:
            json.dump({"model": MODEL, "seed": SAMPLE_SEED, "spent_usd": budget["spent"],
                       "usage_before": before, "usage_after": after, "errors": errors,
                       "n_targets": len(targets), "targets": targets, "panel_cols": panel_cols,
                       "finished_jobs": finished, "predictions": raw}, fh)
        print(f"chunk done: {finished}/600 jobs; spent ${budget['spent']:.3f}; errors {len(errors)}; usage after: {after}")
        if finished < len(pids) * 3:
            print("INCOMPLETE: re-run --run to continue", flush=True)
    res, rates = score(raw, pids, targets, col2entry, w13, w4)
    res["panel_LONG"] = panel(raw, pids, panel_cols, col2entry, w4)
    res["pass_rules"] = {
        "twin_beats_demo": res["paired"]["LONG_minus_DEMO"][1] > 0,
        "depth_helps": (res["paired"]["LONG_minus_SHORT"][1] > 0
                        and res["paired"]["LONG_minus_SHORT"][0] >= 0.02)}
    with open(f"{OUT}/results.json", "w") as fh:
        json.dump(res, fh, indent=1)
    print(json.dumps(res, indent=1)[:3000])

if __name__ == "__main__":
    main()
