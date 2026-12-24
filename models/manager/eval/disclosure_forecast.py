"""Predict whether the next user turn discloses at least one new SGD fact."""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
import random
from statistics import mean
import struct
import sys

from .trickle_sgd import PINS, first_disclosures


def examples(dialogues):
    data = []
    for group, dialogue in enumerate(dialogues):
        truth = iter(first_disclosures(dialogue))
        history = []
        for turn in dialogue["turns"]:
            if turn["speaker"] == "USER":
                visible = "\n".join(history[-4:])[-600:]
                prompt = (
                    "<|im_start|>user\nService conversation so far:\n" + visible +
                    "\nWill the next USER turn give any new detail of their request "
                    "(e.g. date, location or preference) not already stated? "
                    "Reply Y or N.<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n"
                )
                if prompt.count("<|im_start|>") != 2 or prompt.count("<|im_end|>") != 1:
                    raise ValueError("unexpected chat control")
                data.append((group, prompt, int(bool(next(truth)))))
            history.append(turn["speaker"] + ": " + turn["utterance"])
    return data


def pack(prompts):
    buf = bytearray()
    for idx, prompt in enumerate(prompts):
        raw = prompt.encode()
        buf.extend(struct.pack("<II", idx, len(raw)))
        buf.extend(raw)
    return bytes(buf)


def parse(lines, count):
    if len(lines) != count * 2:
        raise ValueError("missing or extra predictions")
    arms = [[], []]
    for i, line in enumerate(lines):
        idx, arm, length, yes, no = line.split()
        if (int(idx), int(arm)) != divmod(i, 2) or not 0 < int(length) <= 2048:
            raise ValueError("invalid prediction order or token count")
        if i % 2 and length != prev:
            raise ValueError("unequal prompt lengths")
        prev = length
        y, n = float(yes), float(no)
        if not (0 <= y <= 1 and 0 <= n <= 1 and math.isclose(y+n, 1, abs_tol=1e-12, rel_tol=0)):
            raise ValueError("invalid probability")
        arms[i % 2].append(y)
    return arms


def starts(data):
    return [i == 0 or row[0] != data[i-1][0] for i, row in enumerate(data)]


def report(dev, test, predictions):
    first_dev, first = starts(dev), starts(test)
    rates = {s: mean(row[2] for row, flag in zip(dev, first_dev) if flag == s)
             for s in (True, False)}
    truth = [row[2] for row in test]
    qwen, manager = predictions
    arms = dict(qwen=qwen, manager=manager, dev_rate=[mean(t[2] for t in dev)]*len(test),
                dev_by_turn=[rates[f] for f in first])
    loss = {k: [(p-y)**2 for p, y in zip(v, truth, strict=True)] for k, v in arms.items()}
    groups = {}
    for i, row in enumerate(test):
        groups.setdefault(row[0], []).append(i)
    rng = random.Random(1215)
    draws = [rng.choices(list(groups), k=len(groups)) for _ in range(2000)]
    delta = {}
    for name in ("qwen", "dev_rate", "dev_by_turn"):
        sums = {g: sum(loss["manager"][i]-loss[name][i] for i in ids)
                for g, ids in groups.items()}
        diffs = sorted(sum(sums[g] for g in draw)/sum(len(groups[g]) for g in draw)
                       for draw in draws)
        delta[name] = [sum(sums.values())/len(test), diffs[49], diffs[1949]]
    return dict(dialogues=len(groups), turns=len(test), new_facts_turns=sum(truth),
                brier={k: mean(v) for k, v in loss.items()}, manager_minus=delta,
                by_turn={key: {k: mean(x for x, flag in zip(v, first) if flag == s)
                               for k, v in loss.items()}
                         for key, s in (("first", True), ("later", False))})


def run(root, scores=None):
    splits = {}
    for path, expected in PINS.items():
        raw = (root/path).read_bytes()
        if hashlib.sha256(raw).hexdigest() != expected:
            raise ValueError("source digest mismatch")
        if path.endswith(".json"):
            splits[path.split("/")[0]] = examples(json.loads(raw))
    test = splits["test"]
    prompts = list(dict.fromkeys(row[1] for row in test))
    binary = pack(prompts)
    if scores is None:
        sys.stdout.buffer.write(binary)
        return
    header, *lines = scores.read_text().splitlines()
    digest = hashlib.sha256(binary).hexdigest()
    if header != digest:
        raise ValueError("input digest mismatch")
    lookup = {p: i for i, p in enumerate(prompts)}
    arms = [[probs[lookup[row[1]]] for row in test] for probs in parse(lines, len(prompts))]
    result = report(splits["dev"], test, arms)
    result.update(is_synthetic_score=True, sha256=digest, model_calls=2*len(prompts),
                  source="Google Research SGD test/dialogues_001.json, CC BY-SA 4.0",
                  scope="New INFORM next turn, conditional Y/N. Not an official Persimmon score.")
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    run(*(Path(x) for x in sys.argv[1:]))
