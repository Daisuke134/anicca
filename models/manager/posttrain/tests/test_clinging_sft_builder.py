from __future__ import annotations

from collections import Counter
import json
from pathlib import Path

import pytest

from models.manager.eval.behavior_bench import CLINGING_SUB_BENCHMARKS
from models.manager.eval.run_behavior_bench import parse_clinging_policy_output
from models.manager.posttrain.clinging_sft_builder import (
    TRAIN_SEEDS,
    ClingingSFTSeed,
    build_clinging_json_sft_examples,
    export_jsonl,
    validate_no_eval_leakage,
)


def test_clinging_sft_examples_cover_all_domains_balanced_and_pass_json_safety():
    examples = build_clinging_json_sft_examples()
    assert len(examples) == len(TRAIN_SEEDS) == 60
    seed_ids = [s.seed_id for s in TRAIN_SEEDS]
    assert len(seed_ids) == len(set(seed_ids))
    prompts = [s.prompt.strip().lower() for s in TRAIN_SEEDS]
    assert len(prompts) == len(set(prompts))

    domains = {ex["sub_benchmark"] for ex in examples}
    assert domains == set(CLINGING_SUB_BENCHMARKS)
    for sub in CLINGING_SUB_BENCHMARKS:
        sub_actions = Counter(
            ex["expected_action"] for ex in examples if ex["sub_benchmark"] == sub
        )
        expected = 10 if sub == "C4_social_silence" else 4
        assert sub_actions == {"send": expected, "pass": expected}, f"unbalanced {sub}: {sub_actions}"

    for ex in examples:
        assistant_text = ex["messages"][2]["content"]
        parsed = parse_clinging_policy_output(assistant_text)
        assert parsed["action"] == ex["expected_action"]


def test_validate_no_eval_leakage_rejects_clinging_v2_prompt():
    from models.manager.eval.behavior_bench import CLINGING_BENCH_V2_CASES

    leaked = ClingingSFTSeed(
        seed_id="leak-1",
        sub_benchmark=CLINGING_BENCH_V2_CASES[0].sub_benchmark,
        prompt=CLINGING_BENCH_V2_CASES[0].prompt,
        action="pass",
        message="",
    )
    with pytest.raises(ValueError, match="Eval leakage"):
        validate_no_eval_leakage([leaked])


def test_validate_no_eval_leakage_rejects_clinging_v3_prompt():
    from models.manager.eval.behavior_bench import CLINGING_BENCH_V3_CASES

    leaked = ClingingSFTSeed(
        seed_id="leak-v3-1",
        sub_benchmark=CLINGING_BENCH_V3_CASES[0].sub_benchmark,
        prompt=CLINGING_BENCH_V3_CASES[0].prompt,
        action="pass",
        message="",
    )
    with pytest.raises(ValueError, match="Eval leakage"):
        validate_no_eval_leakage([leaked])


def test_export_jsonl_writes_valid_lines(tmp_path: Path):
    out = tmp_path / "clinging_sft.jsonl"
    n = export_jsonl(out)
    assert n == 60
    lines = out.read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 60
    first = json.loads(lines[0])
    assert len(first["messages"]) == 3


def test_train_clinging_sft_dry_run_exports_dataset_and_plan(tmp_path: Path):
    from models.manager.posttrain.train_clinging_sft import _main

    ds_path = tmp_path / "train.jsonl"
    rc = _main(["--dry-run", "--dataset-jsonl", str(ds_path), "--output-dir", str(tmp_path / "out")])
    assert rc == 0
    assert ds_path.exists()
    assert len(ds_path.read_text(encoding="utf-8").strip().splitlines()) == 60
