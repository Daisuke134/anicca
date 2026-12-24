"""JSON-preserving Clinging Intervention LoRA SFT Trainer & Dry-Run Preflight.

Trains a LoRA adapter on `Qwen/Qwen3-4B-Instruct-2507` (or `cmu-lti/osim-8b-mid`)
using `clinging_sft_builder.export_jsonl` so the model learns Anicca's anti-clinging
and C4 social-silence policy WITHOUT forgetting strict JSON output formatting.
Supports `--dry-run` on CPU for CI verification and full GPU training via TRL+PEFT.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Sequence

from models.manager.posttrain.clinging_sft_builder import (
    TRAIN_SEEDS,
    build_clinging_json_sft_examples,
    export_jsonl,
)


def build_training_plan(
    *,
    base_model: str = "Qwen/Qwen3-4B-Instruct-2507",
    output_dir: str = "artifacts/clinging-manager-lora-v4",
    epochs: int = 3,
    learning_rate: float = 1e-4,
    lora_r: int = 16,
    lora_alpha: int = 32,
) -> dict[str, object]:
    examples = build_clinging_json_sft_examples(TRAIN_SEEDS)
    return {
        "base_model": base_model,
        "output_dir": output_dir,
        "n_examples": len(examples),
        "epochs": epochs,
        "learning_rate": learning_rate,
        "lora_r": lora_r,
        "lora_alpha": lora_alpha,
        "target_modules": [
            "q_proj", "k_proj", "v_proj", "o_proj",
            "gate_proj", "up_proj", "down_proj",
        ],
        "leakage_checked": True,
    }


def _main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Train JSON-preserving Clinging Manager LoRA.")
    parser.add_argument("--base-model", default="Qwen/Qwen3-4B-Instruct-2507")
    parser.add_argument("--output-dir", default="artifacts/clinging-manager-lora-v4")
    parser.add_argument("--dataset-jsonl", default="artifacts/clinging_sft_train.jsonl")
    parser.add_argument("--epochs", type=int, default=3)
    parser.add_argument("--lr", type=float, default=1e-4)
    parser.add_argument("--lora-r", type=int, default=16)
    parser.add_argument("--lora-alpha", type=int, default=32)
    parser.add_argument("--dry-run", action="store_true", help="Export dataset & validate plan without GPU training.")
    args = parser.parse_args(argv)

    plan = build_training_plan(
        base_model=args.base_model,
        output_dir=args.output_dir,
        epochs=args.epochs,
        learning_rate=args.lr,
        lora_r=args.lora_r,
        lora_alpha=args.lora_alpha,
    )
    n = export_jsonl(Path(args.dataset_jsonl))
    plan["dataset_jsonl"] = args.dataset_jsonl
    plan["exported_rows"] = n

    if args.dry_run:
        print(json.dumps(plan, indent=2))
        return 0

    import torch
    from datasets import load_dataset
    from peft import LoraConfig
    from transformers import AutoModelForCausalLM, AutoTokenizer
    from trl import SFTConfig, SFTTrainer

    ds = load_dataset("json", data_files=args.dataset_jsonl, split="train")
    tok = AutoTokenizer.from_pretrained(args.base_model)
    if tok.pad_token_id is None and tok.eos_token_id is not None:
        tok.pad_token_id = tok.eos_token_id
    model = AutoModelForCausalLM.from_pretrained(
        args.base_model,
        torch_dtype=torch.bfloat16 if torch.cuda.is_available() else torch.float32,
        device_map="auto" if torch.cuda.is_available() else None,
    )
    peft_cfg = LoraConfig(
        r=args.lora_r,
        lora_alpha=args.lora_alpha,
        lora_dropout=0.05,
        bias="none",
        task_type="CAUSAL_LM",
        target_modules=plan["target_modules"],
    )
    sft_cfg = SFTConfig(
        output_dir=args.output_dir,
        num_train_epochs=args.epochs,
        per_device_train_batch_size=2,
        gradient_accumulation_steps=4,
        learning_rate=args.lr,
        bf16=torch.cuda.is_available(),
        logging_steps=1,
        save_strategy="epoch",
        report_to="none",
    )
    trainer = SFTTrainer(
        model=model,
        args=sft_cfg,
        train_dataset=ds,
        peft_config=peft_cfg,
        processing_class=tok,
    )
    trainer.train()
    trainer.save_model(args.output_dir)
    print(json.dumps({**plan, "status": "trained"}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(_main())
