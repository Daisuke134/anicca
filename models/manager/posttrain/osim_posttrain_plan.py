"""R-12 pre-GPU plan: OSim-8B QLoRA SFT on <<choice>> spans, then CORO + DR-weighted RL.

This module is everything that can be decided and tested before a GPU is
available, so the GPU run is one command once compute exists:

1. ``split_choice_text``: Psych-101 style transcripts mark each human choice as
   ``<<choice>>``. Each choice becomes a prompt/completion pair so the loss is
   on the choice only (TRL SFTTrainer ``completion_only_loss``), matching the
   Centaur recipe and ``choice_mask_dataset.build_choice_masked_labels``.
2. ``build_permutation_augmented_pairs`` & ``compute_order_flip_rate``:
   Deterministic option-order permutation augmentation and paired invariance
   measurement to eliminate position bias before GPU spend (v6 failed with
   87.6%–89.8% option-order flip).
3. ``QLoRAPlan``: QLoRA settings from Dettmers et al. 2023 (4-bit NF4, double
   quantization, bf16 compute, LoRA on all linear layers, paged AdamW) and the
   TRL SFTTrainer docs (adapter learning rate around 1e-4..2e-4,
   ``quantization_config`` + ``peft_config``).
4. ``dr_weighted_coro_targets``: ratio diagnostics only = CORO/GRPO group
   advantage (``intervention_gym.compute_coro_group_advantages``) times a
   clipped importance weight pi_new/pi_logged. This alone is not AIPW.
5. ``PreGpuDiagnostics`` & ``preflight``: refuses to start a GPU run when the
   data-rights lane, the plan, the real-data count, or pre-GPU v6 diagnostics
   (order flip, choice NLL collapse, OOD class coverage, router non-zero rate)
   would make the result unusable.

No model is downloaded and nothing is trained here.
"""
from __future__ import annotations

import math
import re
from dataclasses import asdict, dataclass, field
from typing import Sequence

from models.manager.posttrain.training_sources import SOURCES, TrainingSource, assemble_lane
from models.manager.simulation.intervention_gym import compute_coro_group_advantages

_CHOICE = re.compile(r'<<(.+?)>>', re.S)
QWEN3_LINEAR_MODULES = ('q_proj', 'k_proj', 'v_proj', 'o_proj', 'gate_proj', 'up_proj', 'down_proj')


def split_choice_text(text: str) -> list[dict[str, str]]:
    """Turn one transcript into prompt/completion pairs, one per <<choice>>.

    The prompt is everything before the choice (earlier choices stay in the
    context as plain text, without markers); the completion is the choice
    text. Raises if the transcript has no choice, so a run can never fall back
    to unmasked full-sequence loss.
    """
    pairs: list[dict[str, str]] = []
    cursor = 0
    context = ''
    for m in _CHOICE.finditer(text):
        context += text[cursor:m.start()]
        choice = m.group(1)
        if not choice.strip():
            raise ValueError('empty <<choice>> span')
        pairs.append({'prompt': context, 'completion': choice})
        context += choice
        cursor = m.end()
    if not pairs:
        raise ValueError('No <<choice>> span found; refusing unmasked SFT example')
    return pairs


def build_permutation_augmented_pairs(
    prompt_prefix: str,
    options: Sequence[tuple[str, str]],
    chosen_label: str,
    *,
    prompt_suffix: str = '\nChoice: ',
) -> list[dict[str, str]]:
    """Generate cyclic option-order permutations preserving the semantic target.

    Given ``options = [(label_0, desc_0), (label_1, desc_1), ...]``, each
    cyclic shift rotates which description is assigned to each fixed slot label
    so every option appears in every slot across the training batch. The target
    completion is remapped to the slot label holding ``chosen_label``'s
    original description, preventing QLoRA SFT from memorizing slot position.
    """
    if len(options) < 2:
        raise ValueError('At least 2 options are required for permutation augmentation')
    labels = [lbl.strip() for lbl, _ in options]
    descs = [desc.strip() for _, desc in options]
    if any(not lbl for lbl in labels) or any(not desc for desc in descs):
        raise ValueError('Option labels and descriptions must be non-empty')
    if len(set(labels)) != len(labels):
        raise ValueError('Option labels must be unique')
    target_key = chosen_label.strip()
    if target_key not in labels:
        raise ValueError(f'chosen_label {chosen_label!r} not found in options')

    orig_idx = labels.index(target_key)
    semantic_target = descs[orig_idx]
    n = len(options)
    out: list[dict[str, str]] = []
    for shift in range(n):
        rotated_descs = descs[shift:] + descs[:shift]
        option_lines = '\n'.join(f'{lbl}: {desc}' for lbl, desc in zip(labels, rotated_descs))
        remapped_idx = (orig_idx - shift) % n
        remapped_label = labels[remapped_idx]
        prefix = prompt_prefix.rstrip('\n')
        prompt = f'{prefix}\n{option_lines}{prompt_suffix}' if prefix else f'{option_lines}{prompt_suffix}'
        out.append(
            {
                'prompt': prompt,
                'completion': remapped_label,
                'permutation_id': str(shift),
                'semantic_target': semantic_target,
            }
        )
    return out


def compute_order_flip_rate(
    original_semantic_preds: Sequence[str],
    swapped_semantic_preds: Sequence[str],
) -> float:
    """Return fraction of paired evaluations whose semantic prediction flipped."""
    if not original_semantic_preds:
        raise ValueError('Prediction sequences must be non-empty')
    if len(original_semantic_preds) != len(swapped_semantic_preds):
        raise ValueError('original_semantic_preds and swapped_semantic_preds must have the same length')
    flips = sum(1 for a, b in zip(original_semantic_preds, swapped_semantic_preds) if a != b)
    return flips / len(original_semantic_preds)


@dataclass(frozen=True)
class PreGpuDiagnostics:
    """Small-scale diagnostic receipt required before spending paid GPU compute.

    Directly guards against the Manager v6 failure modes (87.6%–89.8%
    option-order flip, NLL 3.007 discrimination collapse, 0%–33.3% OOD class
    coverage, and 0% router activation).
    """

    order_flip_rate: float
    heldout_choice_nll: float
    uniform_baseline_nll: float
    ood_class_coverage: float
    router_nonzero_rate: float
    max_order_flip_rate: float = 0.15
    min_ood_class_coverage: float = 0.80

    def validate(self) -> list[str]:
        problems: list[str] = []
        if not math.isfinite(self.order_flip_rate) or not (0.0 <= self.order_flip_rate <= 1.0):
            problems.append(f'order_flip_rate out of range: {self.order_flip_rate}')
        elif self.order_flip_rate > self.max_order_flip_rate:
            problems.append(
                f'order_flip_rate {self.order_flip_rate:.3f} exceeds pre-GPU cap {self.max_order_flip_rate:.3f}'
            )
        if not math.isfinite(self.heldout_choice_nll) or self.heldout_choice_nll < 0.0:
            problems.append(f'heldout_choice_nll invalid: {self.heldout_choice_nll}')
        elif not math.isfinite(self.uniform_baseline_nll) or self.uniform_baseline_nll <= 0.0:
            problems.append(f'uniform_baseline_nll invalid: {self.uniform_baseline_nll}')
        elif self.heldout_choice_nll >= self.uniform_baseline_nll:
            problems.append(
                f'discrimination collapse: heldout_choice_nll {self.heldout_choice_nll:.3f} '
                f'>= uniform baseline {self.uniform_baseline_nll:.3f}'
            )
        if not math.isfinite(self.ood_class_coverage) or not (0.0 <= self.ood_class_coverage <= 1.0):
            problems.append(f'ood_class_coverage out of range: {self.ood_class_coverage}')
        elif self.ood_class_coverage < self.min_ood_class_coverage:
            problems.append(
                f'ood_class_coverage {self.ood_class_coverage:.3f} below pre-GPU floor {self.min_ood_class_coverage:.3f}'
            )
        if not math.isfinite(self.router_nonzero_rate) or not (0.0 <= self.router_nonzero_rate <= 1.0):
            problems.append(f'router_nonzero_rate out of range: {self.router_nonzero_rate}')
        elif self.router_nonzero_rate <= 0.0:
            problems.append('router_nonzero_rate is 0.0 (router inactive; refuse GPU spend)')
        return problems


@dataclass(frozen=True)
class QLoRAPlan:
    base_model: str = 'cmu-lti/osim-8b-mid'
    load_in_4bit: bool = True
    bnb_4bit_quant_type: str = 'nf4'
    bnb_4bit_use_double_quant: bool = True
    bnb_4bit_compute_dtype: str = 'bfloat16'
    lora_r: int = 64
    lora_alpha: int = 16
    lora_dropout: float = 0.1  # QLoRA paper: 0.1 for <=13B models
    target_modules: tuple[str, ...] = QWEN3_LINEAR_MODULES
    learning_rate: float = 2e-4
    optim: str = 'paged_adamw_32bit'
    lr_scheduler_type: str = 'constant'
    max_grad_norm: float = 0.3
    warmup_ratio: float = 0.03
    per_device_train_batch_size: int = 1
    gradient_accumulation_steps: int = 16
    num_train_epochs: int = 1
    max_length: int = 4096
    completion_only_loss: bool = True
    seed: int = 1212

    def validate(self) -> list[str]:
        problems: list[str] = []
        if not self.load_in_4bit or self.bnb_4bit_quant_type != 'nf4':
            problems.append('QLoRA needs 4-bit NF4 base weights')
        if not self.bnb_4bit_use_double_quant:
            problems.append('double quantization off (QLoRA default is on)')
        if set(self.target_modules) != set(QWEN3_LINEAR_MODULES):
            problems.append('LoRA must cover all linear layers (QLoRA finding)')
        if not 1e-5 <= self.learning_rate <= 3e-4:
            problems.append(f'learning_rate {self.learning_rate} outside adapter range 1e-5..3e-4')
        if not self.completion_only_loss:
            problems.append('loss must be on <<choice>> completions only')
        if self.lora_r <= 0 or self.lora_alpha <= 0:
            problems.append('LoRA rank and alpha must be positive')
        return problems

    def hf_kwargs(self) -> dict[str, dict]:
        """Keyword arguments for BitsAndBytesConfig, LoraConfig and SFTConfig."""
        return {
            'bnb': {
                'load_in_4bit': self.load_in_4bit,
                'bnb_4bit_quant_type': self.bnb_4bit_quant_type,
                'bnb_4bit_use_double_quant': self.bnb_4bit_use_double_quant,
                'bnb_4bit_compute_dtype': self.bnb_4bit_compute_dtype,
            },
            'lora': {
                'r': self.lora_r,
                'lora_alpha': self.lora_alpha,
                'lora_dropout': self.lora_dropout,
                'target_modules': list(self.target_modules),
                'task_type': 'CAUSAL_LM',
            },
            'sft': {
                'learning_rate': self.learning_rate,
                'optim': self.optim,
                'lr_scheduler_type': self.lr_scheduler_type,
                'max_grad_norm': self.max_grad_norm,
                'warmup_ratio': self.warmup_ratio,
                'per_device_train_batch_size': self.per_device_train_batch_size,
                'gradient_accumulation_steps': self.gradient_accumulation_steps,
                'num_train_epochs': self.num_train_epochs,
                'max_length': self.max_length,
                'completion_only_loss': self.completion_only_loss,
                'bf16': self.bnb_4bit_compute_dtype == 'bfloat16',
                'seed': self.seed,
            },
        }


def dr_weighted_coro_targets(
    rewards: Sequence[float],
    pi_new: Sequence[float],
    pi_logged: Sequence[float],
    *,
    clip: float = 5.0,
    min_logged: float = 0.05,
) -> list[float]:
    """Diagnostic only: CORO group advantage x clipped importance weight.

    ``pi_logged`` is the logged propensity of the action actually taken; the
    Spec 3 selector keeps it in [0.05, 0.95], so values too close to either endpoint
    mean a broken log and are refused instead of silently exploding.
    """
    n = len(rewards)
    if not (n == len(pi_new) == len(pi_logged)):
        raise ValueError('rewards, pi_new and pi_logged must have the same length')
    if not 0.05 <= min_logged <= 0.5:
        raise ValueError('both arms require probability >= 0.05')
    if any(type(r) not in (int, float) or not math.isfinite(r) for r in rewards):
        raise ValueError('invalid rewards')
    if not math.isfinite(clip) or clip <= 1.0:
        raise ValueError('clip must be > 1')
    adv = compute_coro_group_advantages(list(rewards))
    out: list[float] = []
    for a, p, q in zip(adv, pi_new, pi_logged):
        if type(p) not in (int, float) or not 0.0 <= p <= 1.0:
            raise ValueError(f'pi_new out of range: {p}')
        if type(q) not in (int, float) or not min_logged <= q <= 1 - min_logged:
            raise ValueError(f'logged propensity {q} lacks overlap; refuse broken log')
        w = min(p / q, clip)
        out.append(a * w)
    return out


@dataclass
class Preflight:
    lane: str
    ok: bool
    blockers: list[str] = field(default_factory=list)
    usable_sources: list[str] = field(default_factory=list)
    weights_release: str = ''
    plan: dict = field(default_factory=dict)


def preflight(
    lane: str,
    plan: QLoRAPlan | None = None,
    sources: Sequence[TrainingSource] = SOURCES,
    *,
    gpu_available: bool = False,
    min_real_cases_for_stage2: int = 100,
    v6_diagnostics: PreGpuDiagnostics | None = None,
) -> Preflight:
    plan = plan or QLoRAPlan()
    report = assemble_lane(lane, sources)
    blockers = list(report.blockers) + plan.validate()
    base = next(s for s in sources if s.kind == 'base_model')
    if base.hub_id != plan.base_model:
        blockers.append(f'plan base {plan.base_model} is not the rights-checked base {base.hub_id}')
    real = next((s for s in sources if s.kind == 'first_party_logs'), None)
    min_real_cases_for_stage2 = max(100, min_real_cases_for_stage2)
    real_rows = real.rows_available if real else None
    if type(real_rows) is not int or real_rows < min_real_cases_for_stage2:
        count = real_rows if type(real_rows) is int and real_rows >= 0 else 'unmeasured'
        blockers.append(
            f'Stage 2 DR-weighted RL needs >= {min_real_cases_for_stage2} consented real cases; have {count} (R-10)'
        )
    if v6_diagnostics is not None:
        blockers.extend(v6_diagnostics.validate())
    if not gpu_available:
        blockers.append('no GPU allocated (R-12 needs paid or granted GPU compute)')
    return Preflight(
        lane=lane,
        ok=not blockers,
        blockers=blockers,
        usable_sources=report.usable,
        weights_release=report.weights_release,
        plan=asdict(plan),
    )


if __name__ == '__main__':  # pragma: no cover - manual readout
    import json

    for lane in ('research', 'commercial'):
        print(json.dumps(asdict(preflight(lane)), ensure_ascii=False, indent=1))
