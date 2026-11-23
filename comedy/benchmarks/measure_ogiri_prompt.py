#!/usr/bin/env python3
"""Measure the old vs half-length ogiri answer prompt from recorded text responses.

Offline only: this script never calls a model. It compares prompt templates and
already-recorded answers, and refuses to invent a win rate without a real judge.
"""

from __future__ import annotations

import argparse
import json
import statistics
from pathlib import Path
from typing import Any


def load_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"{path}: expected a JSON object")
    return value


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for lineno, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not raw.strip():
            continue
        try:
            value = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise ValueError(f"{path}:{lineno}: invalid JSON: {exc}") from exc
        if not isinstance(value, dict):
            raise ValueError(f"{path}:{lineno}: expected a JSON object")
        rows.append(value)
    return rows


def build_prompt(template: str, topic: str) -> str:
    return template.format(topic=topic)


def p50(values: list[float]) -> float | None:
    if not values:
        return None
    return statistics.median(values)


def win_rate(rows: list[dict[str, Any]]) -> str:
    """Return a win rate only when a real judge recorded a winner for every pair."""
    winners = [row.get("winner") for row in rows if row.get("winner") is not None]
    if not winners or len(winners) != len(rows):
        return "not measured"
    if any(winner not in {"old", "new", "tie"} for winner in winners):
        raise ValueError("winner must be old, new, or tie")
    decided = [winner for winner in winners if winner != "tie"]
    if not decided:
        return "not measured"
    return f"{sum(winner == 'new' for winner in decided) / len(decided):.3f}"


def measure(config: dict[str, Any], rows: list[dict[str, Any]]) -> dict[str, Any]:
    templates = {name: variant["template"] for name, variant in config["variants"].items()}
    prompts = {
        name: [build_prompt(template, topic["text"]) for topic in config["topics"]]
        for name, template in templates.items()
    }
    by_variant: dict[str, list[dict[str, Any]]] = {name: [] for name in templates}
    for row in rows:
        variant = row.get("variant")
        if variant not in by_variant:
            raise ValueError(f"unknown variant: {variant!r}")
        by_variant[variant].append(row)

    result: dict[str, Any] = {
        "category": config.get("category"),
        "topics": [topic["id"] for topic in config["topics"]],
        "variants": {},
    }
    for name, template in templates.items():
        variant_rows = by_variant[name]
        responses = [row["response"] for row in variant_rows if isinstance(row.get("response"), str)]
        latencies = [
            float(row["latency_ms"])
            for row in variant_rows
            if isinstance(row.get("latency_ms"), (int, float)) and not isinstance(row.get("latency_ms"), bool)
        ]
        result["variants"][name] = {
            "label": config["variants"][name].get("label"),
            "prompt_chars_template": len(template),
            "prompt_chars_avg_with_topics": round(
                statistics.mean(len(prompt) for prompt in prompts[name]), 2
            ),
            "responses": len(responses),
            "avg_chars": round(statistics.mean(len(text) for text in responses), 2) if responses else None,
            "p50_latency_ms": round(p50(latencies), 1) if latencies else "not measured",
        }

    old = result["variants"]["old"]
    new = result["variants"]["new"]
    if old["avg_chars"] and new["avg_chars"]:
        result["avg_chars_ratio_new_over_old"] = round(new["avg_chars"] / old["avg_chars"], 3)
    result["prompt_template_ratio_new_over_old"] = round(
        new["prompt_chars_template"] / old["prompt_chars_template"], 3
    )
    result["win_rate"] = win_rate(rows)
    result["funniness"] = "NOT_MEASURED"
    return result


def metrics_line(result: dict[str, Any]) -> str:
    old = result["variants"]["old"]
    new = result["variants"]["new"]
    return (
        f"avg_chars {old['avg_chars']}->{new['avg_chars']} | "
        f"prompt_chars {old['prompt_chars_template']}->{new['prompt_chars_template']} "
        f"({result['prompt_template_ratio_new_over_old']:.0%}) | "
        f"p50_ms {old['p50_latency_ms']}->{new['p50_latency_ms']} | "
        f"win_rate {result['win_rate']}"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--responses", type=Path, nargs="+", required=True)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    config = load_json(args.config)
    rows: list[dict[str, Any]] = []
    for path in args.responses:
        rows.extend(load_jsonl(path))
    result = measure(config, rows)
    text = json.dumps(result, ensure_ascii=False, indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text + "\n", encoding="utf-8")
    print(text)
    print(metrics_line(result))


if __name__ == "__main__":
    main()
