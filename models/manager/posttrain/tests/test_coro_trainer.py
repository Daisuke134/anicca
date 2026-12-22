"""CPU checks for the text pair objective. No model downloads or training jobs."""
from importlib.util import find_spec
import json
import math
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from models.manager.posttrain.train_coro_rl import (
    CoroExample, clip_importance_ratio, compute_coro_step_loss, load_and_validate_coro_jsonl,
)


class ScalarTests(unittest.TestCase):
    def test_exact_boundaries_and_explicit_provenance(self):
        with TemporaryDirectory() as root:
            path = Path(root) / "pairs.jsonl"
            row = dict(prompt="a ", chosen=" say", rejected="quiet\n")
            path.write_text(json.dumps(dict(row, is_synthetic=False)))
            example, = load_and_validate_coro_jsonl(path)
            self.assertEqual((example.prompt, example.chosen, example.rejected), tuple(row.values()))
            self.assertFalse(example.is_synthetic)
            for invalid in (row, dict(row, is_synthetic="false"),
                            dict(row, is_synthetic=True, chosen=None),
                            dict(row, is_synthetic=True, rejected="  ")):
                path.write_text(json.dumps(invalid))
                with self.assertRaises(ValueError):
                    load_and_validate_coro_jsonl(path)

    def test_nonfinite_weight_cannot_turn_into_full_credit(self):
        for value in (math.nan, math.inf, -math.inf):
            with self.subTest(value=value), self.assertRaises(ValueError):
                clip_importance_ratio(value)

    def test_invalid_penalties_are_rejected(self):
        for beta, penalty in ((0, .1), (math.nan, .1), (.1, -.1), (.1, math.inf)):
            with self.subTest(beta=beta, penalty=penalty), self.assertRaises(ValueError):
                compute_coro_step_loss(chosen_logp=0, rejected_logp=0,
                                       ref_chosen_logp=0, ref_rejected_logp=0,
                                       beta=beta, beta_kl=penalty)


@unittest.skipUnless(find_spec("torch"), "requires PyTorch")
class PairTests(unittest.TestCase):
    def test_clipped_weights_penalty_and_gradients(self):
        import torch
        from models.manager.posttrain.coro_trainer import pair_loss

        chosen = torch.tensor([-1., -4.], requires_grad=True)
        rejected = torch.tensor([-3., -2.], requires_grad=True)
        ref_c, ref_r = torch.tensor([-2., -3.]), torch.tensor([-2., -2.])
        weights = torch.tensor([.1, 4.])
        losses = pair_loss(chosen, rejected, ref_c, ref_r, weights, .5, .2)
        expected = [compute_coro_step_loss(
            chosen_logp=c, rejected_logp=r, ref_chosen_logp=a, ref_rejected_logp=b,
            dr_weight=w, beta=.5, beta_kl=.2)["total_loss"]
            for c, r, a, b, w in zip(*[t.tolist() for t in (chosen, rejected, ref_c, ref_r, weights)])]
        torch.testing.assert_close(losses, torch.tensor(expected), atol=1e-6, rtol=0)
        losses.sum().backward()
        dc, dr = chosen.detach() - ref_c, rejected.detach() - ref_r
        slope = -.5 * weights.clamp(.5, 2.) * torch.sigmoid(-.5 * (dc - dr))
        torch.testing.assert_close(chosen.grad, slope + .2 * dc)
        torch.testing.assert_close(rejected.grad, -slope + .2 * dr)
        with self.assertRaises(ValueError):
            pair_loss(chosen, rejected, ref_c, ref_r, weights[:1], .5, .2)
        with self.assertRaises(ValueError):
            pair_loss(chosen, rejected, ref_c, ref_r, torch.tensor([1., math.inf]), .5, .2)
        for beta, penalty in ((0., .1), (.1, -2.)):
            with self.subTest(beta=beta, penalty=penalty), self.assertRaises(ValueError):
                pair_loss(chosen, rejected, ref_c, ref_r, weights, beta, penalty)


@unittest.skipUnless(all(find_spec(p) for p in ("trl", "torch", "peft", "datasets")), "requires TRL stack")
class TrainerTests(unittest.TestCase):
    def test_actual_trl_batch_and_peft_reference(self):
        import torch
        from datasets import Dataset
        from peft import LoraConfig
        from tokenizers import Tokenizer
        from tokenizers.models import WordLevel
        from tokenizers.pre_tokenizers import Whitespace
        from transformers import PreTrainedTokenizerFast, Qwen3Config, Qwen3ForCausalLM
        from trl import DPOConfig, DPOTrainer
        from models.manager.posttrain.coro_trainer import make_trainer

        torch.manual_seed(1216)
        words = ["<pad>", "<unk>", "<eos>", "a", "b", "say", "ask", "quiet"]
        raw = Tokenizer(WordLevel({s: i for i, s in enumerate(words)}, unk_token="<unk>"))
        raw.pre_tokenizer = Whitespace()
        tok = PreTrainedTokenizerFast(tokenizer_object=raw, pad_token="<pad>",
                                      eos_token="<eos>", unk_token="<unk>")
        model = Qwen3ForCausalLM(Qwen3Config(
            vocab_size=len(tok), hidden_size=16, intermediate_size=32, num_hidden_layers=1,
            num_attention_heads=2, num_key_value_heads=1, head_dim=8,
            eos_token_id=tok.eos_token_id, pad_token_id=tok.pad_token_id))
        examples = [CoroExample("a", "say", "quiet", .5, "synthetic", True, "a"),
                    CoroExample("a b ", "ask", "say ask", 2., "synthetic", True, "b")]
        with TemporaryDirectory() as directory:
            cfg = DPOConfig(output_dir=directory, report_to="none", use_cpu=True, bf16=False,
                            gradient_accumulation_steps=4, per_device_train_batch_size=2,
                            disable_tqdm=True, beta=.5)
            trainer = make_trainer(model, tok, LoraConfig(r=2, lora_alpha=4, target_modules=["q_proj", "v_proj"]),
                                   examples, cfg, beta_kl=.2)
            batch = next(iter(trainer.get_train_dataloader()))
            weights = batch["dr_weight"]
            self.assertEqual(sorted(weights.tolist()), [.5, 2.])
            self.assertEqual(batch["input_ids"].shape[0], 4)
            expected = {tok.convert_tokens_to_ids("say"): .5, tok.convert_tokens_to_ids("ask"): 2.}
            for i, weight in enumerate(weights.tolist()):
                first = batch["input_ids"][i][batch["completion_mask"][i].bool()][0]
                self.assertEqual(weight, expected[first.item()])

            # Move the new adapter off its zero-output initialization, without an optimizer.
            with torch.no_grad():
                for name, param in trainer.model.named_parameters():
                    if "lora_B" in name:
                        param.normal_(0, .25)
            base_batch = {k: v for k, v in batch.items() if k != "dr_weight"}
            stock = DPOTrainer.compute_loss(trainer, trainer.model, base_batch)
            weighted, _ = trainer.compute_loss(trainer.model, batch, return_outputs=True)
            weighted.backward()
            self.assertTrue(any(p.grad is not None and p.grad.abs().sum() > 0
                                for p in trainer.model.parameters() if p.requires_grad))
            swapped = trainer.compute_loss(trainer.model, {**batch, "dr_weight": weights.flip(0)})
            self.assertGreater(abs((swapped - weighted).item()), 1e-6)
            trainer.beta_kl = 0.
            no_penalty = trainer.compute_loss(trainer.model, batch)
            self.assertGreater((weighted - no_penalty).item(), 1e-7)
            plain = trainer.compute_loss(trainer.model, {**batch, "dr_weight": torch.ones_like(weights)})
            torch.testing.assert_close(plain, stock)

            # Match a final 2 + 1 window against a single 3-pair backward pass.
            trainer.beta_kl = .2
            records = [trainer.train_dataset[i] for i in (0, 1, 1)]
            trainer.model.zero_grad()
            whole = trainer.compute_loss(trainer.model, trainer.data_collator(records))
            whole.backward()
            grads = [p.grad.clone() for p in trainer.model.parameters() if p.requires_grad]
            trainer.model.zero_grad()
            batches, count = trainer.get_batch_samples(iter([batch, trainer.data_collator(records[2:])]),
                                                       4, trainer.args.device)
            trainer.current_gradient_accumulation_steps = len(batches)
            loss = sum(trainer.training_step(trainer.model, b, count) for b in batches)
            torch.testing.assert_close(loss, whole.detach())
            for p, expected in zip((p for p in trainer.model.parameters() if p.requires_grad), grads):
                torch.testing.assert_close(p.grad, expected, atol=1e-6, rtol=1e-5)
            self.assertEqual(count, 3)

            for new, length in (("quiet", None), ("say", 2)):
                with self.subTest(new=new, length=length), self.assertRaises(ValueError):
                    cfg.max_length = length
                    bad = Dataset.from_list([dict(prompt="a", chosen=new, rejected="quiet", dr_weight=1.)])
                    trainer._prepare_dataset(bad, tok, cfg, "train")
