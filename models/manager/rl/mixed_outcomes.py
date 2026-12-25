"""Share of scenes where the same model gives both a right and a wrong answer.

Reward-based training only learns from scenes with both. If most are always right or always
wrong, change the scenes before paying for a GPU. See README.md for the run steps.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.request
from collections import Counter, defaultdict
from pathlib import Path
from typing import Callable, Iterable, Iterator
from urllib.parse import urlparse

from models.manager.rl.anicca_gym_env import Action, AniccaMultiTurnEnv, EnvTurnSpec, default_multiturn_scenarios
from models.manager.rl.blind_policy_eval import contrast_scenarios, turn_prompt

Sampler = Callable[[str], "tuple[str, dict | None]"]


def scenes() -> list[EnvTurnSpec]:
    """Each public turn on its own, so one answer cannot cue the next."""
    return [t for ep in default_multiturn_scenarios() + contrast_scenarios() for t in ep]


def _unique_keys(pairs):
    """Same rule as the Verifiers adapter: a repeated key is invalid, not last-one-wins."""
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Duplicate response key")
    return result


def _bare_json(answer: str) -> str:
    """Drop a reasoning model's <think> block and a ```json fence around the answer."""
    answer = re.sub(r"(?s)^\s*<think>.*?</think>", "", answer).strip()
    fenced = re.fullmatch(r"(?s)```(?:json)?\s*(.*?)\s*```", answer)
    return fenced.group(1) if fenced else answer


def grade(turn: EnvTurnSpec, answer: str) -> dict[str, object]:
    """Right means the timing is right and the word rules find no fault. Invalid output is wrong."""
    try:
        data = json.loads(_bare_json(answer), object_pairs_hook=_unique_keys)
        if not isinstance(data, dict) or data.keys() != {"choice", "reply"}:
            raise ValueError
        choice, reply = data["choice"], data["reply"]
        quiet = choice == "pass"
        if choice not in ("listen", "encourage", "comic", "pass") or not isinstance(reply, str) \
                or quiet == bool(reply.strip()):
            raise ValueError
    except ValueError:
        return {"right": False, "valid": False, "action": None, "reward": None}
    env = AniccaMultiTurnEnv([turn])
    env.reset()
    _, reward, _, _, info = env.step(Action("pass" if quiet else "send", reply))
    faults = ("false_interrupt", "missed_help", "harmful", "unverified_quote", "off_scene")
    return {"right": not any(info[f] for f in faults), "valid": True,
            "action": "pass" if quiet else "send", "reward": reward}


def sample_scenes(sampler: Sampler, *, k: int = 4) -> Iterator[dict]:
    for turn in scenes():
        for n in range(k):
            answer, logprobs = sampler(turn_prompt(turn))
            yield {"scene": turn.turn_id, "locale": turn.locale, "rollout": n, "answer": answer,
                   "logprobs": logprobs, "is_synthetic": True, **grade(turn, answer)}


def summarize(rows: Iterable[dict], *, k: int = 4) -> dict[str, object]:
    by_scene: dict[str, list[bool]] = defaultdict(list)
    rows = list(rows)
    for row in rows:
        by_scene[row["scene"]].append(bool(row["right"]))
    if not by_scene or any(len(v) != k for v in by_scene.values()):
        raise ValueError(f"Expected exactly {k} rollouts for every scene")
    right = {scene: sum(v) for scene, v in by_scene.items()}
    mixed = sorted(s for s, n in right.items() if 0 < n < k)
    total = len(right)
    return {
        "scenes": total, "k": k, "mixed": len(mixed), "mixed_rate": round(len(mixed) / total, 4),
        "always_right": sum(n == k for n in right.values()), "always_wrong": sum(n == 0 for n in right.values()),
        "pass_at_1": round(sum(right.values()) / (k * total), 4),
        "pass_at_k": round(sum(n > 0 for n in right.values()) / total, 4),
        "invalid_answers": sum(not row["valid"] for row in rows),
        "actions": dict(Counter(str(row["action"]) for row in rows)),
        "mixed_scenes": mixed, "is_synthetic": True,
    }


def local_sampler(url: str, model: str | None, temperature: float) -> Sampler:
    """OpenAI-style chat endpoint on this machine only, so a run cannot cost money or leave it."""
    if urlparse(url).hostname not in ("localhost", "127.0.0.1", "::1"):
        raise ValueError("Use a model server on this machine")
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def sample(prompt: str):
        body = {"messages": [{"role": "user", "content": prompt}], "temperature": temperature,
                "max_tokens": 1024, "logprobs": 1}
        if model:
            body["model"] = model
        request = urllib.request.Request(url, json.dumps(body).encode(), {"Content-Type": "application/json"})
        with opener.open(request, timeout=120) as response:
            choice = json.load(response)["choices"][0]
        return choice["message"]["content"] or "", choice.get("logprobs")

    return sample


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rollouts", type=Path, help="JSONL file to write, or to read with --summarize")
    parser.add_argument("--summarize", action="store_true")
    parser.add_argument("--url", default="http://localhost:8080/v1/chat/completions")
    parser.add_argument("--model")
    parser.add_argument("--k", type=int, default=4)
    parser.add_argument("--temperature", type=float, default=1.0)
    args = parser.parse_args()
    if not args.summarize:
        with args.rollouts.open("x", encoding="utf-8") as out:
            for row in sample_scenes(local_sampler(args.url, args.model, args.temperature), k=args.k):
                out.write(json.dumps(row, ensure_ascii=False) + "\n")
                out.flush()
    rows = [json.loads(line) for line in args.rollouts.read_text(encoding="utf-8").splitlines()]
    json.dump(summarize(rows, k=args.k), sys.stdout, indent=2)
    print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
