"""Compile twin-scoped founder human labels into Judge few-shot and SFT/DPO datasets."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

DEFAULT_INPUT = Path("models/manager/eval/human_labels/founder-daisuke-001.jsonl")
DEFAULT_OUT_DIR = Path("models/manager/eval/human_labels/compiled")


def load_twin_labels(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for idx, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = line.strip()
        if not line:
            continue
        row = json.loads(line)
        for req in ("case_id", "twin_id", "labeler_id", "human_pass", "reason_ja"):
            if req not in row:
                raise ValueError(f"Row {idx} missing required field: {req}")
        rows.append(row)
    return rows


def compile_labels(rows: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    judge_few_shot: list[dict[str, Any]] = []
    dpo_pairs: list[dict[str, Any]] = []
    sft_seeds: list[dict[str, Any]] = []

    for r in rows:
        base_meta = {
            "case_id": r["case_id"],
            "sub_benchmark": r.get("sub_benchmark", ""),
            "failure_mode": r.get("failure_mode", "intervention_quality"),
            "twin_id": r["twin_id"],
            "labeler_id": r["labeler_id"],
            "scope": r.get("scope", "personal_twin_preference"),
            "labelled_at": r.get("labelled_at", ""),
        }
        judge_few_shot.append({
            **base_meta,
            "human_pass": bool(r["human_pass"]),
            "critique_ja": r["reason_ja"],
        })
        if "chosen" in r and "rejected" in r:
            dpo_pairs.append({
                **base_meta,
                "chosen_option": r["chosen"],
                "rejected_option": r["rejected"],
                "critique_ja": r["reason_ja"],
            })
        if r["human_pass"] is True:
            sft_seeds.append({
                **base_meta,
                "guidance_ja": r["reason_ja"],
            })

    return {
        "judge_few_shot": judge_few_shot,
        "dpo_pairs": dpo_pairs,
        "sft_seeds": sft_seeds,
    }


def write_compiled(compiled: dict[str, list[dict[str, Any]]], out_dir: Path) -> dict[str, int]:
    out_dir.mkdir(parents=True, exist_ok=True)
    counts: dict[str, int] = {}
    for name, items in compiled.items():
        target = out_dir / f"{name}.jsonl"
        payload = "".join(json.dumps(item, ensure_ascii=False) + "\n" for item in items)
        target.write_text(payload, encoding="utf-8")
        counts[name] = len(items)
    return counts


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    args = parser.parse_args()

    rows = load_twin_labels(args.input)
    compiled = compile_labels(rows)
    counts = write_compiled(compiled, args.out_dir)
    print(json.dumps({"input_rows": len(rows), "compiled": counts}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
