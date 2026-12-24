"""Anonymous six-seat group forecasting and automated forced-choice replay."""
import argparse
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import random
import statistics

from .behavioral_extensions import score_behavioral_extensions

SHA256 = "69b3cdac6967058c945c1bab2f453affb0c72ff1a21dc4c4a88f4b0b07aebeac"
ACTIONS = (0, 2, 4)
BASE = "3605803b982cb64aead44f6c1b2ae36e3acdb41d8e46c8a94c6533bc4c67e597"
ADAPTER = "87919ea48a08692d027f4c0d29616219bf93f5a376bfb0d952accd8be68feba2"


def groups(rows):
    """Only retain past and target choices, erasing all seat and group keys."""
    teams = {}
    for row in rows:
        if not row['group'] or not row['player']:
            raise ValueError("missing seat")
        seat = teams.setdefault(row['group'], {}).setdefault(row['player'], {})
        turn, action = int(row['round']), int(row['actions'])
        if turn in seat or turn not in range(1, 11) or action not in ACTIONS:
            raise ValueError("invalid or duplicated choice")
        seat[turn] = action
    if len(teams) != 12:
        raise ValueError("expected twelve control groups")
    examples = []
    for team in teams.values():
        if len(team) != 6 or any(len(seat) != 10 for seat in team.values()):
            raise ValueError("incomplete group")
        rounds = [[seat[i] for seat in team.values()] for i in range(1, 7)]
        examples.append((rounds[:5], rounds[5]))
    return examples


def read(path):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != SHA256:
        raise ValueError("unexpected source file")
    return groups(csv.DictReader(io.StringIO(raw.decode()), delimiter=";"))


def prompt(history):
    if len(history) != 5 or any(len(turn) != 6 for turn in history):
        raise ValueError("only five complete turns")
    return ("Six humans each start with 40 units. Over 10 simultaneous rounds each gives "
            "0, 2 or 4 units per round. If the final pooled total is below 120, each risks "
            "losing their remainder with 90% probability. Players observe past contributions. "
            "Same six seats, rounds 1 to 5:\n" + "\n".join(" ".join(map(str, x)) for x in history)
            + f"\nPooled so far: {sum(map(sum, history))}. Predict their actual choices for "
            "round 6, in seat order. Output six space-separated numbers, each 0, 2 or 4.")


def judge(examples, holdout):
    """Transition counts. Denominators for the same six past actions cancel."""
    counts = {(a, b): 1 for a in ACTIONS for b in ACTIONS}
    for i, (past, _) in enumerate(examples):
        if i != holdout:
            for x, y in zip(past, past[1:]):
                for pair in zip(x, y, strict=True):
                    counts[pair] += 1
    return counts


def choose(counts, last, side_a, side_b):
    def likelihood(row):
        return math.prod(counts[pair] for pair in zip(last, row, strict=True))
    a, b = likelihood(side_a), likelihood(side_b)
    return ("A" if a >= b else "B"), a == b


def blinded(examples, predictions, name):
    sides = ["A", "B"] * 6
    random.Random(42).shuffle(sides)
    results = {}
    for key in ("fooled", "mirrored"):
        records, ties = [], 0
        for i, ((past, truth), forecast) in enumerate(zip(examples, predictions, strict=True)):
            truth_first = (sides[i] == 'A') == (key == 'fooled')
            pair = (truth, forecast) if truth_first else (forecast, truth)
            decision, tie = choose(judge(examples, i), past[-1], *pair)
            ties += int(tie)
            records.append(dict(case_id=f"g{i+1:02}", slice_name="multi_user_turing",
                                model_id=name, source_dataset="zenodo-6561426-control",
                                is_synthetic=False, human_side="A" if truth_first else "B",
                                judge_human_side=decision))
        summary = score_behavioral_extensions(records)['by_slice']['multi_user_turing']
        results[key] = summary['fooled_rate']
        results['ties'] = ties
    results['half_credit'] = (results['fooled'] + results['mirrored']) / 2
    return results


def losses(examples, predictions):
    if len(examples) != 12 or len(predictions) != 12:
        raise ValueError("expected twelve forecasts")
    for row in predictions:
        if len(row) != 6 or any(type(v) is not int or v not in ACTIONS for v in row):
            raise ValueError("invalid action")
    return [[abs(a - b) for a, b in zip(truth, forecast, strict=True)]
            for (_, truth), forecast in zip(examples, predictions, strict=True)]


def evaluate(examples, predictions, name):
    err = losses(examples, predictions)
    return dict(correct=sum(row.count(0) for row in err), exact_groups=sum(not any(row) for row in err),
                mae=sum(map(sum, err))/72,
                total_mae=statistics.mean(abs(sum(y)-sum(p)) for (_, y), p in
                                          zip(examples, predictions, strict=True)),
                blind=blinded(examples, predictions, name))


def compare(examples, first, second):
    diffs = [(sum(a)-sum(b))/6 for a, b in zip(losses(examples, first), losses(examples, second),
                                               strict=True)]
    rng = random.Random(42)
    draws = [statistics.fmean(rng.choices(diffs, k=12)) for _ in range(2000)]
    q = statistics.quantiles(draws, n=40, method="inclusive")
    return dict(delta=statistics.fmean(diffs), ci95=[q[0], q[-1]])


def infer(prompts, base, adapter, *, threads=4):
    from llama_cpp import Llama, LlamaGrammar, __version__
    if __version__ != '0.3.38':
        raise ValueError("unexpected runtime")
    for path, expected in [(base, BASE), (adapter, ADAPTER)]:
        if path:
            with path.open("rb") as f:
                if hashlib.file_digest(f, "sha256").hexdigest() != expected:
                    raise ValueError("weight mismatch")
    model = Llama(model_path=str(base), lora_path=str(adapter) if adapter else None,
                  n_ctx=512, n_threads=threads, n_threads_batch=threads, n_gpu_layers=0, seed=42, verbose=False)
    grammar = LlamaGrammar.from_string('root ::= [024] (" " [024]){5}', verbose=False)
    forecasts = []
    for text in prompts:
        response = model.create_chat_completion(
            messages=[{"role": "user", "content": text}],
            grammar=grammar, temperature=0, seed=42, max_tokens=24)["choices"][0]
        if response["finish_reason"] != "stop":
            raise ValueError("truncated response")
        forecasts.append([int(x) for x in response["message"]["content"].split()])
    return forecasts, __version__


def run(examples, base, adapter):
    forecasts, version = infer([prompt(past) for past, _ in examples], base, adapter)
    return dict(source=SHA256, base=BASE, adapter=ADAPTER if adapter else None, runtime=version,
                forecasts=forecasts, metrics=evaluate(examples, forecasts, 'manager' if adapter else 'base'))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("base", type=Path)
    parser.add_argument("--adapter", type=Path)
    args = parser.parse_args()
    print(json.dumps(run(read(args.csv), args.base, args.adapter), indent=2))


if __name__ == "__main__":
    main()
