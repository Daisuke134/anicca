"""Text-only, pair-weighted objective for TRL 1.20.0. Imported only on the trainer path."""
from dataclasses import dataclass
import math
from typing import Callable

import torch


def pair_loss(chosen, rejected, ref_chosen, ref_rejected, weights, beta, beta_kl):
    """Return one loss per pair, using the scalar probe's squared log-ratio penalty."""
    if not math.isfinite(beta) or beta <= 0 or not math.isfinite(beta_kl) or beta_kl < 0:
        raise ValueError("Expected finite beta > 0 and beta_kl >= 0")
    if weights.ndim != 1 or not weights.numel() or any(
        t.shape != weights.shape for t in (chosen, rejected, ref_chosen, ref_rejected)
    ):
        raise ValueError("Expected one weight and four log probabilities per pair")
    if not torch.isfinite(weights).all():
        raise ValueError("Expected finite pair weights")
    dc = chosen.float() - ref_chosen.float()
    dr = rejected.float() - ref_rejected.float()
    contrast = torch.nn.functional.softplus(-beta * (dc - dr))
    loss = weights.float().clamp(.5, 2.) * contrast + .5 * beta_kl * (dc.square() + dr.square())
    if not torch.isfinite(loss).all():
        raise ValueError("Nonfinite pair loss")
    return loss


@dataclass
class WeightedCollator:
    collate: Callable

    def __call__(self, examples):
        batch = self.collate(examples)
        batch["dr_weight"] = torch.tensor([row["dr_weight"] for row in examples], dtype=torch.float32)
        return batch


def make_trainer(model, tokenizer, peft, examples, config, *, beta_kl):
    from datasets import Dataset
    import trl

    if trl.__version__ != "1.20.0":
        raise RuntimeError("Install trl==1.20.0 for the verified text loss path")
    if config.world_size != 1 or config.n_gpu > 1:
        raise ValueError("The weighted text path supports single-device training only")

    class PairTrainer(trl.DPOTrainer):
        # Trainer must not divide a second time by the number of microbatches.
        loss_is_scaled_for_ga = True

        def _get_num_items_in_batch(self, batch_samples, device):
            return sum(batch["dr_weight"].numel() for batch in batch_samples)

        def _prepare_dataset(self, dataset, processing_class, args, dataset_name):
            # Concatenation can merge the last prompt token into each answer.
            eos = processing_class.eos_token_id
            if eos is None:
                raise ValueError("Text pairs require an EOS token")

            def encode(row):
                prompt = processing_class.encode(row["prompt"])
                answers = []
                for key in ("chosen", "rejected"):
                    ids = processing_class.encode(row[key], add_special_tokens=False)
                    if not prompt or not ids:
                        raise ValueError("Empty prompt or answer tokens")
                    if ids[-1] != eos:
                        ids.append(eos)
                    if args.max_length is not None and len(prompt) + len(ids) > args.max_length:
                        raise ValueError("Pair exceeds max_length")
                    answers.append(ids)
                if answers[0] == answers[1]:
                    raise ValueError("Indistinguishable answer tokens")
                return dict(prompt_ids=prompt, chosen_ids=answers[0], rejected_ids=answers[1])

            return dataset.map(encode, remove_columns=["prompt", "chosen", "rejected"])

        def compute_loss(self, model, inputs, return_outputs=False, num_items_in_batch=None):
            # TRL orders the entire chosen half before the rejected half.
            data = {k: inputs[k] for k in ("input_ids", "attention_mask", "completion_mask")}
            reference = self.ref_model if self.ref_model is not None else self.model
            ref_c, ref_r = self.compute_ref_log_probs(reference, data)
            mask = data.pop("completion_mask")
            labels = data["input_ids"].masked_fill(mask == 0, -100)
            output = model(**data, labels=labels, fused_lm_head=True, use_cache=False)
            logps = output.log_probs[:, -(mask.shape[1] - 1):].float().sum(dim=1)
            chosen, rejected = logps.chunk(2)
            losses = pair_loss(chosen, rejected, ref_c, ref_r, inputs["dr_weight"], self.beta, self.beta_kl)
            loss = losses.mean() if num_items_in_batch is None else losses.sum() / num_items_in_batch
            return (loss, output) if return_outputs else loss

    config.remove_unused_columns = False
    dataset = Dataset.from_list([
        dict(prompt=e.prompt, chosen=e.chosen, rejected=e.rejected, dr_weight=e.dr_weight) for e in examples
    ])
    trainer = PairTrainer(model=model, args=config, train_dataset=dataset,
                          peft_config=peft, processing_class=tokenizer)
    trainer.data_collator = WeightedCollator(trainer.data_collator)
    trainer.beta_kl = beta_kl
    return trainer
