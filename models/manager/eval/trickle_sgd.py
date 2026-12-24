"""R-07 Trickle protocol calibration on pinned Google SGD annotations.

Run python -m models.manager.eval.trickle_sgd for aggregate JSON only.
Counterfactual schedules know the full fact inventory. These scores describe
timing sensitivity, not a model, spontaneous human behavior, or user benefit.
"""
from __future__ import annotations

import hashlib
import json
import random
import urllib.request

from .behavioral_extensions import score_behavioral_extensions

REPO = "google-research-datasets/dstc8-schema-guided-dialogue"
REVISION = "e852981ae34990f4358979625854259302feaa78"
PINS = {
    "LICENSE.txt": "71a43a169b52bb1b39510b65ec5b43b4bbb59196d449a835fe58b50af6a72742",
    "dev/dialogues_001.json": "fe3a8ed9e160c15e20e7cfd16d03734b4473df0d3864f2ad687ea9eeee5eea52",
    "test/dialogues_001.json": "1fa13b0fe607100bc66ed15e0490df9c52a2cec087ca9733e0f506755eef0ada",
}


def first_disclosures(dialogue):
    """Replace each distinct USER INFORM fact with a dialogue-local ID."""
    ids = {}
    turns = []
    for turn in dialogue["turns"]:
        if turn["speaker"] != "USER":
            continue
        turns.append([])
        for frame in turn["frames"]:
            for action in frame["actions"]:
                if action["act"] != "INFORM" or not action["slot"]:
                    continue
                for value in action["canonical_values"]:
                    key = (frame["service"], action["slot"], value.casefold().strip())
                    if key[2] and key not in ids:
                        ids[key] = str(len(ids) + 1)
                        turns[-1].append(ids[key])
    return turns


def _schedules(turns, rngs):
    yield "oracle", turns
    facts = [fact for row in turns for fact in row]
    for name, target in (("all_first", 0), ("all_last", -1)):
        predicted = [[] for _ in turns]
        predicted[target] = facts
        yield name, predicted
    for seed, rng in rngs.items():
        times = [i for i, row in enumerate(turns) for _ in row]
        rng.shuffle(times)
        predicted = [[] for _ in turns]
        for fact, time in zip(facts, times):
            predicted[time].append(fact)
        yield f"shuffle_{seed}", predicted


def score_dialogues(dialogues):
    """Score one split at a time, resetting the H08 RNGs for each split."""
    rngs = {seed: random.Random(seed) for seed in range(8101, 8106)}
    arms = {}
    n = facts = late = user_turns = 0
    for dialogue in dialogues:
        turns = first_disclosures(dialogue)
        if not any(turns):
            continue
        n += 1
        user_turns += len(turns)
        count = sum(map(len, turns))
        facts += count
        late += count - len(turns[0])
        for name, predicted in _schedules(turns, rngs):
            arms.setdefault(name, []).append({
                "case_id": str(n), "slice_name": "trickle_test", "model_id": name,
                "source_dataset": "SGD", "is_synthetic": True,
                "human_turns": turns, "model_turns": predicted,
            })
    if n == 0:
        raise ValueError("no eligible SGD dialogues")
    schedules = {}
    for name, rows in arms.items():
        result = score_behavioral_extensions(rows)["by_slice"]["trickle_test"]
        # Each schedule emits every fact exactly once. The historical H08
        # exact-turn precision, exact-turn recall and their F1 therefore agree.
        schedules[name] = {key: result[key] for key in ("precision", "recall", "f1")}
        schedules[name]["legacy_exact_f1"] = result["precision"]
    return {
        "dialogues": len(dialogues), "eligible": n, "excluded_no_inform": len(dialogues) - n,
        "user_turns": user_turns, "facts": facts, "after_first": late, "schedules": schedules,
    }


def _read(url):
    with urllib.request.urlopen(url, timeout=60) as response:
        return response.read()


def run(read=_read):
    splits = {}
    for path, expected in PINS.items():
        raw = read(f"https://raw.githubusercontent.com/{REPO}/{REVISION}/{path}")
        if hashlib.sha256(raw).hexdigest() != expected:
            raise ValueError(f"SHA-256 mismatch for {path}")
        if path.endswith(".json"):
            splits[path.split("/")[0]] = score_dialogues(json.loads(raw))
    return {
        "source": {
            "url": f"https://github.com/{REPO}/tree/{REVISION}",
            "credit": "Google Research, SGD, Rastogi et al. (AAAI 2020), doi:10.1609/aaai.v34i05.6394",
            "license": "CC-BY-SA-4.0", "license_url": "https://creativecommons.org/licenses/by-sa/4.0/",
            "sha256": PINS,
        },
        "protocol": "managerbench_v2_behavioral_v1",
        "slice": "trickle_test",
        "is_synthetic_score": True,
        "scope": "Scripted schedules of annotated first disclosures. All facts known upfront. "
                 "No model inference, human outcome measurement or official Persimmon score.",
        "metrics": "Exact-turn precision and cumulative recall across prefixes. "
                   "Legacy H08 F1 used exact turns for both.",
        "splits": splits,
    }


if __name__ == "__main__":
    print(json.dumps(run(), sort_keys=True, indent=2))
