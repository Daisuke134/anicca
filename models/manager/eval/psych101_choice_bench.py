"""R-07 L3 second real-data suite: Psych-101 human choice prediction (500 cases).

Why this exists
---------------
The first R-07 suite (real_policy_bench.py) is one RCT (Hillstrom) where the
women's e-mail helps almost everyone, so always-send is the ceiling and no
send/pass policy can beat it unconstrained (anicca#9869). The roadmap gap for
R-07 also names the other spec sources (Twin-2K-500, Psych-101, SocSci210,
MaMe-Re, Oogiri-Master) and real failure traces. This module adds Psych-101
(Binz et al., Centaur; Apache-2.0, marcelbinz/Psych-101) as a second,
non-Hillstrom real-data suite with the same shape as the Hillstrom suite:
500 real cases, deterministic construction, baselines scored on the same
rows, and a CI gate an arm must clear.

Task shape
----------
Each case is one real participant transcript. The target is the participant's
LAST recorded choice (the text inside the final <<...>>). The context is the
transcript up to that choice, so an adapter predicts what this real person
did next. There is no hand-written label: the label is the observed choice.

Baselines (the always-send analogue is population_mode)
-------------------------------------------------------
- population_mode: the most frequent last-choice among OTHER participants in
  the same experiment within the sampled pool (leave-one-out). This is the
  strong "send to everyone / predict the crowd" baseline an arm must beat.
- first_choice_repeat: repeat the participant's own first recorded choice
  (self-history baseline).
- uniform_random over the experiment's observed last-choice set (seeded).

Failure traces
--------------
`failure_traces(cases, predictions)` returns the real cases a predictor got
wrong, with experiment, participant, gold choice, predicted choice and a
context hash, so failures are inspectable real transcripts rather than
aggregate scores. The receipt builder records population_mode failures as
the baseline failure-trace set.

Data access
-----------
prompts_training.jsonl is 859 MB; we never download it whole. The builder
reads deterministic byte ranges spread across the file (HTTP Range), parses
complete JSONL rows, and requires at least two markers with no blank choices.
The receipt pins the source URL, byte ranges, row counts and a SHA-256 of
the sampled raw bytes, so the suite is reproducible and auditable.
"""
from __future__ import annotations

import collections
import hashlib
import json
import random
import re
import urllib.request
from dataclasses import dataclass

PSYCH101_URL = (
    "https://huggingface.co/datasets/marcelbinz/Psych-101"
    "/resolve/main/prompts_training.jsonl"
)
PSYCH101_LICENSE = "apache-2.0"
CHOICE_RE = re.compile(r"<<(.*?)>>", re.S)
# Deterministic spread across the 859,179,475-byte file (verified 2026-12-13).
DEFAULT_OFFSETS = tuple(i * 40_000_000 for i in range(20))
DEFAULT_RANGE_BYTES = 2_000_000


@dataclass(frozen=True)
class ChoiceCase:
    case_id: str
    experiment: str
    participant: str
    context: str  # transcript up to (not including) the final choice marker
    gold_choice: str  # the participant's observed final choice
    first_choice: str
    n_choices: int
    source: str = "psych101"
    is_synthetic: bool = False


def parse_transcript(text: str) -> tuple[str, str, str, int] | None:
    """Return (context, gold, first, n_choices) for complete choice histories."""
    matches = list(CHOICE_RE.finditer(text))
    # Filtering out a blank final choice would leave the target in the context.
    choices = [m.group(1).strip() for m in matches]
    if len(choices) < 2 or not all(choices):
        return None
    last = matches[-1]
    context = text[: last.start()].rstrip()
    if not context:
        return None
    return context, choices[-1], choices[0], len(choices)


def cases_from_rows(rows: list[dict], n: int = 500, *, seed: int = 0) -> list[ChoiceCase]:
    """Deterministic n-case suite, round-robin across experiments for diversity."""
    by_exp: dict[str, list[ChoiceCase]] = collections.defaultdict(list)
    seen: set[tuple[str, str]] = set()
    for row in rows:
        exp = str(row.get("experiment", ""))
        part = str(row.get("participant", ""))
        if not exp or (exp, part) in seen:
            continue
        parsed = parse_transcript(str(row.get("text", "")))
        if parsed is None:
            continue
        seen.add((exp, part))
        context, gold, first, n_choices = parsed
        by_exp[exp].append(
            ChoiceCase(
                case_id=f"psych101-{exp}-{part}",
                experiment=exp,
                participant=part,
                context=context,
                gold_choice=gold,
                first_choice=first,
                n_choices=n_choices,
            )
        )
    rng = random.Random(seed)
    for exp in by_exp:
        rng.shuffle(by_exp[exp])
    chosen: list[ChoiceCase] = []
    exps = sorted(by_exp)
    while len(chosen) < n and any(by_exp[e] for e in exps):
        for exp in exps:
            if by_exp[exp] and len(chosen) < n:
                chosen.append(by_exp[exp].pop())
    if len(chosen) < n:
        raise ValueError(f"requested {n} cases but only {len(chosen)} real rows parsed")
    return chosen


def fetch_sample_rows(
    offsets=DEFAULT_OFFSETS,
    range_bytes: int = DEFAULT_RANGE_BYTES,
    url: str = PSYCH101_URL,
) -> tuple[list[dict], dict]:
    """Read deterministic byte ranges; return (rows, provenance)."""
    rows: list[dict] = []
    digest = hashlib.sha256()
    ranges = []

    def _fetch(off):
        if type(range_bytes) is not int or range_bytes <= 0 or type(off) is not int or off < 0:
            raise ValueError('Invalid requested range')
        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": "anicca-managerbench-r07",
                "Range": f"bytes={off}-{off + range_bytes - 1}",
            },
        )
        with urllib.request.urlopen(req, timeout=180) as resp:
            expected = f"bytes {off}-{off + range_bytes - 1}/"
            span = resp.headers.get("Content-Range", "")
            if (resp.status != 206 or not span.startswith(expected)
                    or not span[len(expected):].isascii() or not span[len(expected):].isdigit()
                    or int(span[len(expected):]) < off + range_bytes):
                raise ValueError("Unexpected Psych-101 byte range")
            data = resp.read(range_bytes + 1)
            if len(data) != range_bytes:
                raise ValueError("Wrong Psych-101 range length")
            return data

    # Parallel range reads (order preserved) so the 40 MB sample does not
    # serialize on per-request latency.
    import concurrent.futures

    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        chunks = list(pool.map(_fetch, offsets))
    for off, data in zip(offsets, chunks):
        digest.update(data)
        ranges.append([off, off + len(data) - 1])
        lines = data.split(b"\n")
        # First and last lines of a range may be truncated rows; drop them
        # unless the range starts at byte 0.
        body = lines[1:-1] if off > 0 else lines[:-1]
        for line in body:
            if not line.strip():
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    provenance = {
        "source_url": url,
        "license": PSYCH101_LICENSE,
        "byte_ranges": ranges,
        "sampled_bytes_sha256": digest.hexdigest(),
        "rows_parsed": len(rows),
        "experiments_seen": len({str(r.get("experiment", "")) for r in rows}),
    }
    return rows, provenance


def _norm(choice: str) -> str:
    return " ".join(str(choice).strip().lower().split())


def baseline_predictions(cases: list[ChoiceCase], *, seed: int = 0) -> dict[str, list[str]]:
    """Leave-one-out population mode, self-history repeat, seeded random."""
    gold_by_exp: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    for c in cases:
        gold_by_exp[c.experiment][_norm(c.gold_choice)] += 1
    rng = random.Random(seed)
    pop, first, rand = [], [], []
    for c in cases:
        counter = gold_by_exp[c.experiment].copy()
        counter[_norm(c.gold_choice)] -= 1
        if counter[_norm(c.gold_choice)] <= 0:
            del counter[_norm(c.gold_choice)]
        pop.append(counter.most_common(1)[0][0] if counter else _norm(c.first_choice))
        first.append(_norm(c.first_choice))
        options = sorted(gold_by_exp[c.experiment])
        rand.append(rng.choice(options) if options else "")
    return {"population_mode": pop, "first_choice_repeat": first, "uniform_random": rand}


def score_predictions(cases: list[ChoiceCase], predictions: list[str], *, n_boot: int = 1000, seed: int = 0) -> dict:
    if len(predictions) != len(cases):
        raise ValueError("predictions and cases must have the same length")
    hits = [1.0 if _norm(p) == _norm(c.gold_choice) else 0.0 for p, c in zip(predictions, cases)]
    acc = sum(hits) / len(hits) if hits else 0.0
    rng = random.Random(seed)
    n = len(hits)
    boots = sorted(sum(hits[rng.randrange(n)] for _ in range(n)) / n for _ in range(n_boot)) if n else [0.0]
    lo = boots[int(0.025 * (n_boot - 1))]
    hi = boots[int(0.975 * (n_boot - 1))]
    return {"n": n, "accuracy": round(acc, 4), "ci95": [round(lo, 4), round(hi, 4)]}


def failure_traces(cases: list[ChoiceCase], predictions: list[str], *, limit: int = 50) -> list[dict]:
    """Real cases the predictor got wrong, as inspectable trace records."""
    traces = []
    for case, pred in zip(cases, predictions):
        if _norm(pred) == _norm(case.gold_choice):
            continue
        traces.append(
            {
                "case_id": case.case_id,
                "experiment": case.experiment,
                "participant": case.participant,
                "gold_choice": case.gold_choice,
                "predicted_choice": pred,
                "first_choice": case.first_choice,
                "n_choices_in_transcript": case.n_choices,
                "context_sha256": hashlib.sha256(case.context.encode()).hexdigest(),
                "context_tail": case.context[-400:],
                "is_synthetic": False,
            }
        )
        if len(traces) >= limit:
            break
    return traces


def run_psych101_benchmark(cases: list[ChoiceCase], arms: dict, *, n_boot: int = 1000, seed: int = 0) -> dict:
    """Score adapters (case -> predicted choice string) against the baselines.

    An arm beats a baseline only when its CI lower bound is above the
    baseline point accuracy, mirroring real_policy_bench's gate.
    """
    baselines = {
        name: score_predictions(cases, preds, n_boot=n_boot, seed=seed)
        for name, preds in baseline_predictions(cases, seed=seed).items()
    }
    arm_results = {}
    for name, adapter in arms.items():
        if adapter is None:
            arm_results[name] = None
            continue
        preds, invalid = [], 0
        for case in cases:
            try:
                pred = adapter(case)
            except Exception:  # noqa: BLE001 - a crashing case is scored, not hidden
                pred = None
            if not isinstance(pred, str) or not pred.strip():
                invalid += 1
                pred = ""
            preds.append(pred)
        scored = score_predictions(cases, preds, n_boot=n_boot, seed=seed)
        scored["invalid_outputs"] = invalid
        scored["beats"] = {b: scored["ci95"][0] > s["accuracy"] for b, s in baselines.items()}
        scored["failure_traces"] = failure_traces(cases, preds)
        arm_results[name] = scored
    return {
        "suite": "real_psych101_500",
        "scoring": "exact-match accuracy on the participant's observed final choice, percentile bootstrap 95% CI",
        "n_cases": len(cases),
        "n_experiments": len({c.experiment for c in cases}),
        "is_synthetic": any(c.is_synthetic for c in cases),
        "baselines": baselines,
        "arms": arm_results,
    }


def build_receipt(n: int = 500, *, seed: int = 0) -> dict:
    rows, provenance = fetch_sample_rows()
    cases = cases_from_rows(rows, n=n, seed=seed)
    summary = run_psych101_benchmark(cases, {})
    pop_preds = baseline_predictions(cases, seed=seed)["population_mode"]
    summary["provenance"] = provenance
    summary["baseline_failure_traces"] = failure_traces(cases, pop_preds)
    summary["baseline_failure_trace_count_capped_at"] = 50
    strongest = max(summary["baselines"].items(), key=lambda kv: kv[1]["accuracy"])
    summary["strongest_baseline"] = {"name": strongest[0], "accuracy": strongest[1]["accuracy"]}
    summary["gate"] = (
        "An arm passes L3 on this suite only if its accuracy CI lower bound "
        "exceeds the strongest baseline accuracy on the same rows, "
        "mirroring real_policy_bench's beats gate. Note: Psych-101 randomizes "
        "category labels per participant, so population_mode is weak here and "
        "first_choice_repeat (self-history) is the baseline to beat."
    )
    return summary


if __name__ == "__main__":
    print(json.dumps(build_receipt(), indent=2, ensure_ascii=False))
