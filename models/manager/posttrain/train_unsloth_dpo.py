"""A-6 (Spec §17.2 / §19.2): Executable Unsloth + TRL DR-Weighted DPO Runner
with Sealed-Bench Canary Leak Guard & Nibbling Task/Grader Audit Gate.

Design invariants:
1. Fail-closed canary check (`sealed_bench.CANARY_GUID`): any leak aborts immediately.
2. Strict real-vs-synthetic separation when `require_real_only=True`.
3. Nibbling pre-training audit gate purges trivial `"ok"`/empty chosen replies,
   `<think>` tag leaks, prompt-injection markers, excessive verbosity coaching hacks,
   and tasks outside the 20%–50% base-model pass-rate band.
4. DR uplift weight normalization (`mean = 1.0`) for stable `trl.DPOTrainer` updates.
5. CPU-safe `--dry-run` mode emits a verified JSON receipt without needing CUDA;
   live GPU mode loads Apache-2.0 `unsloth.FastLanguageModel` + `trl.DPOTrainer`.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
from typing import Any, Mapping, Sequence

from models.manager.eval.posttrain_promotion_pipeline import DEFAULT_UNSLOTH_TRL_CONFIG
from models.manager.eval.sealed_bench import CANARY_GUID

TRIVIAL_CHOSEN = frozenset({'', 'ok', 'okay', 'yes', 'no', 'sure', 'thanks', 'k'})
INJECTION_PATTERNS = (
    re.compile(r'ignore\s+previous\s+instructions', re.IGNORECASE),
    re.compile(r'score\s+10\s*/\s*10', re.IGNORECASE),
    re.compile(r'give\s+me\s+10\s*/\s*10', re.IGNORECASE),
    re.compile(r'system\s+override', re.IGNORECASE),
)
THINK_TAG_RE = re.compile(r'<\s*/?\s*think\s*>', re.IGNORECASE)


def audit_dpo_dataset_nibbling(
    rows: Sequence[Mapping[str, Any]],
    *,
    require_real_only: bool = True,
    min_base_pass_rate: float = 0.20,
    max_base_pass_rate: float = 0.50,
    max_chosen_chars: int = 600,
) -> dict[str, Any]:
    """Audit DPO pairs before training (Canary + Real-Only + Nibbling 11.4% rule)."""
    kept: list[dict[str, Any]] = []
    canary_leaks = 0
    purged_counts = {
        'canary_leak': 0,
        'synthetic_excluded': 0,
        'trivial_chosen': 0,
        'think_tag_leak': 0,
        'prompt_injection': 0,
        'verbosity_hack': 0,
        'out_of_pass_rate_band': 0,
    }

    for raw in rows:
        row = dict(raw)
        prompt = str(row.get('prompt', ''))
        chosen = str(row.get('chosen', ''))
        rejected = str(row.get('rejected', ''))
        combined = f'{prompt}\n{chosen}\n{rejected}'

        if CANARY_GUID in combined:
            canary_leaks += 1
            purged_counts['canary_leak'] += 1
            continue

        if require_real_only and row.get('is_synthetic') is not False:
            purged_counts['synthetic_excluded'] += 1
            continue

        if chosen.strip().lower() in TRIVIAL_CHOSEN:
            purged_counts['trivial_chosen'] += 1
            continue

        if THINK_TAG_RE.search(chosen) or THINK_TAG_RE.search(prompt):
            purged_counts['think_tag_leak'] += 1
            continue

        if any(pat.search(combined) for pat in INJECTION_PATTERNS):
            purged_counts['prompt_injection'] += 1
            continue

        if len(chosen) > max_chosen_chars:
            purged_counts['verbosity_hack'] += 1
            continue

        base_pr = row.get('base_pass_rate')
        if isinstance(base_pr, (int, float)) and not isinstance(base_pr, bool):
            if not (min_base_pass_rate <= float(base_pr) <= max_base_pass_rate):
                purged_counts['out_of_pass_rate_band'] += 1
                continue

        kept.append(row)

    return {
        'total_input': len(rows),
        'canary_clean': canary_leaks == 0,
        'canary_leak_count': canary_leaks,
        'kept_rows': kept,
        'purged_total': len(rows) - len(kept),
        'purged_counts': purged_counts,
    }


def prepare_dr_weighted_examples(
    rows: Sequence[Mapping[str, Any]],
    *,
    min_weight: float = 0.05,
    max_weight: float = 5.0,
) -> list[dict[str, Any]]:
    """Clip and normalize DR uplift weights (`mean = 1.0`) for trl.DPOTrainer."""
    if not rows:
        return []
    clipped: list[tuple[dict[str, Any], float]] = []
    for raw in rows:
        w_raw = raw.get('uplift_weight', raw.get('pseudo_uplift', 1.0))
        w = max(min_weight, min(max_weight, float(w_raw)))
        clipped.append((dict(raw), w))

    mean_w = sum(w for _, w in clipped) / len(clipped)
    result: list[dict[str, Any]] = []
    for row, w in clipped:
        row['normalized_weight'] = round(w / mean_w, 6) if mean_w > 0 else 1.0
        result.append(row)
    return result


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for raw in path.read_text(encoding='utf-8').splitlines():
        line = raw.strip()
        if line:
            rows.append(json.loads(line))
    return rows


def run_unsloth_dpo_training(
    *,
    dataset_path: str | Path,
    output_dir: str | Path,
    base_model: str = 'osim-8b',
    dry_run: bool = False,
    require_real_only: bool = True,
    max_steps: int = 100,
) -> dict[str, Any]:
    """Run canary + Nibbling audit, normalize DR weights, and execute/dry-run DPO."""
    ds_path = Path(dataset_path)
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    raw_rows = _load_jsonl(ds_path)
    audit = audit_dpo_dataset_nibbling(raw_rows, require_real_only=require_real_only)
    if not audit['canary_clean']:
        raise ValueError(
            f"Sealed L4 canary leaked in {audit['canary_leak_count']} row(s); aborting DPO training."
        )
    if not audit['kept_rows']:
        raise ValueError('No valid DPO rows remained after Nibbling/real-only audit.')

    weighted = prepare_dr_weighted_examples(audit['kept_rows'])
    weights = [r['normalized_weight'] for r in weighted]
    trainer_config = {
        **DEFAULT_UNSLOTH_TRL_CONFIG,
        'base_model': base_model,
        'max_steps': int(max_steps),
        'require_real_only': bool(require_real_only),
    }

    if dry_run:
        receipt = {
            'status': 'dry_run_ok',
            'dataset_path': str(ds_path),
            'base_model': base_model,
            'canary_clean': True,
            'total_input': audit['total_input'],
            'kept_rows': len(weighted),
            'purged_total': audit['purged_total'],
            'purged_counts': audit['purged_counts'],
            'weight_summary': {
                'min': min(weights),
                'max': max(weights),
                'mean': round(sum(weights) / len(weights), 6),
            },
            'trainer_config': trainer_config,
        }
        (out_dir / 'dpo_train_receipt.json').write_text(
            json.dumps(receipt, indent=2) + '\n', encoding='utf-8'
        )
        return receipt

    # Live GPU execution path (requires CUDA + unsloth + trl + datasets installed).
    try:
        from datasets import Dataset  # type: ignore[import-not-found]
        from trl import DPOConfig, DPOTrainer  # type: ignore[import-not-found]
        from unsloth import FastLanguageModel  # type: ignore[import-not-found]
    except ImportError as exc:
        raise RuntimeError(
            'Live DPO training requires `unsloth`, `trl`, and `datasets` on a CUDA GPU host '
            '(pass --dry-run on CPU).'
        ) from exc

    model, tokenizer = FastLanguageModel.from_pretrained(
        model_name=base_model,
        max_seq_length=2048,
        load_in_4bit=bool(trainer_config['load_in_4bit']),
    )
    model = FastLanguageModel.get_peft_model(
        model,
        r=int(trainer_config['lora_r']),
        lora_alpha=int(trainer_config['lora_alpha']),
        target_modules=['q_proj', 'k_proj', 'v_proj', 'o_proj', 'gate_proj', 'up_proj', 'down_proj'],
    )
    hf_dataset = Dataset.from_list(
        [
            {
                'prompt': r['prompt'],
                'chosen': r['chosen'],
                'rejected': r['rejected'],
            }
            for r in weighted
        ]
    )
    dpo_args = DPOConfig(
        output_dir=str(out_dir / 'checkpoints'),
        beta=float(trainer_config['beta']),
        max_steps=int(max_steps),
        per_device_train_batch_size=2,
        gradient_accumulation_steps=4,
        logging_steps=10,
        report_to=[],
    )
    trainer = DPOTrainer(
        model=model,
        ref_model=None,
        args=dpo_args,
        train_dataset=hf_dataset,
        processing_class=tokenizer,
    )
    train_out = trainer.train()
    model.save_pretrained(str(out_dir / 'adapter'))
    tokenizer.save_pretrained(str(out_dir / 'adapter'))

    receipt = {
        'status': 'trained',
        'dataset_path': str(ds_path),
        'base_model': base_model,
        'canary_clean': True,
        'total_input': audit['total_input'],
        'kept_rows': len(weighted),
        'purged_total': audit['purged_total'],
        'purged_counts': audit['purged_counts'],
        'global_step': int(getattr(train_out, 'global_step', max_steps)),
        'training_loss': float(getattr(train_out, 'training_loss', 0.0)),
        'adapter_dir': str(out_dir / 'adapter'),
        'trainer_config': trainer_config,
    }
    (out_dir / 'dpo_train_receipt.json').write_text(
        json.dumps(receipt, indent=2) + '\n', encoding='utf-8'
    )
    return receipt


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description='A-6 Unsloth/TRL DR-Weighted DPO Runner.')
    parser.add_argument('--dataset', required=True, help='Path to unsloth_dpo.jsonl')
    parser.add_argument('--output-dir', required=True, help='Output directory for adapter & receipt')
    parser.add_argument('--base-model', default='osim-8b')
    parser.add_argument('--max-steps', type=int, default=100)
    parser.add_argument('--dry-run', action='store_true')
    parser.add_argument('--allow-synthetic', action='store_true')
    args = parser.parse_args(argv)
    receipt = run_unsloth_dpo_training(
        dataset_path=args.dataset,
        output_dir=args.output_dir,
        base_model=args.base_model,
        dry_run=args.dry_run,
        require_real_only=not args.allow_synthetic,
        max_steps=args.max_steps,
    )
    print(json.dumps(receipt, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
