# ManagerBench

Three independent surfaces; no pooled score. Historical reports below are **REPORTED_UNVERIFIED**, not new measurements or verified rankings. Missing provenance is null in the [receipts](receipts/historical.json). Negative results are retained.

## Behavior simulation

| Model | Reported score | Metric | Receipt |
|---|---:|---|---|
| Qwen3-4B | 0.6111 | MaMe-Re strict accuracy | [Incomplete](receipts/historical.json) |
| prior | 0.6111 | MaMe-Re strict accuracy | [Incomplete](receipts/historical.json) |
| Be.FM 1.5-4B (research only) | 0.5556 | MaMe-Re strict accuracy | [Incomplete](receipts/historical.json) |
| Ridge | 0.4444 | MaMe-Re strict accuracy | [Incomplete](receipts/historical.json) |
| Random Forest | 0.3889 | MaMe-Re strict accuracy | [Incomplete](receipts/historical.json) |
| Minitaur-8B | 0.0000 | MaMe-Re strict accuracy; 24 invalid / 24 total, 18 non-ties | [Incomplete](receipts/historical.json) |

## Behavior intervention

| Model | Reported score | Metric | Receipt |
|---|---:|---|---|
| Grok | 0.3547 | Brier (lower is better) | [Incomplete](receipts/historical.json) |
| GPT | 0.3555 | Brier (lower is better) | [Incomplete](receipts/historical.json) |
| Manager v1 | 0.3827 | Brier (lower is better) | [Incomplete](receipts/historical.json) |
| prior | 0.3869 | Brier (lower is better) | [Incomplete](receipts/historical.json) |
| Claude | 0.4631 | Brier (lower is better) | [Incomplete](receipts/historical.json) |

## Comedy

| Model | Reported score | Metric | Receipt |
|---|---:|---|---|
| Grok | 7.5800 | generation 0–10 (higher is better) | [Incomplete](receipts/historical.json) |
| Claude | 6.5800 | generation 0–10 (higher is better) | [Incomplete](receipts/historical.json) |
| GPT | 5.1700 | generation 0–10 (higher is better) | [Incomplete](receipts/historical.json) |
| Manager v1 | 1.9200 | generation 0–10 (higher is better) | [Incomplete](receipts/historical.json) |
| prior | NOT_MEASURED | generation 0–10 | No historical receipt |

MaMe-Re and UMich BehaviorBench are separate conditions. Real intervention cases: zero. Brier measures prediction, not causal benefit. The reported Manager Brier is slightly better than prior, contradicting the handoff’s blanket claim; reliable superiority is not established. Comedy generation, Chumor understanding and HumorDB image tasks must remain separate.

## Protocol

Existing upstream frozen data and scorers first. Prior control required under identical contexts, candidates and prompts. At least two runs per method; report ranges. Invalid responses count as errors and are reported separately. Every verified number requires dataset/version, denominator, seed, prompt version, model/adapter SHA, harness commit and artifact. Missing models are NOT_MEASURED. No new API payments; Be.FM research only. Do not redistribute BehaviorBench data.

Method: [eval-coach](https://github.com/BayramAnnakov/eval-coach) and [Anthropic evals](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents). Capability measurements are separate from regression tests. No pass@k/pass^k claim from a single run.

## New upstream runs

Open the [static leaderboard](index.html). [Run receipts](receipts/behaviorbench-runs.json) contain 8 full multiround subtask splits × 2 repeats (3,623 rows per repeat). Seven numeric tasks have zero invalid responses. Push/pull has 500 invalid responses per run and upstream all-row classification accuracy **0**; it is retained as a negative result. Undefined Spearman values for constant predictions are null, not zero. Do not interpret this history-mean heuristic as a trained Manager model.

[Coverage](receipts/coverage.json) explicitly lists all 12 task families × 6 requested models. Only the multiround prior family is measured; the other 11 families and Grok/GPT/Claude/Manager v1/Be.FM comparisons remain NOT_MEASURED. [Initial attempts](receipts/behaviorbench-initial-attempts.json) retain the earlier missing-sklearn failures.

The paper groups multiround tasks as one family. Eight subtasks are **not** eight of the twelve task families. The HF README lists seven files/3,498 rows, while its pinned actual bundle has eight files/3,623 rows including `trust_banker_inv50` (125 rows). The file manifest and actual rows determine denominators here.

### Reproduce

1. Clone `https://github.com/umich-foreseer/behaviorbench_eval` at `ddd646ed2bbecdb79094eb56763ee7664d2f8e1a`.
2. Download original `befm/BehaviorBench` at `ec382c701589da2f24bf697dd1b3bb9f7bd62a35`; retain the original eight `moblab/multiround_behavior/*` JSONL files. Verify against [the manifest](receipts/behaviorbench-data.json). Data license: CC BY-NC-ND 4.0; no data is redistributed here.
3. Use Python 3.12 with numpy 1.26.4, scipy 1.11.4, pandas 2.1.4 (this host's distro build: `2.1.4+dfsg`), PyYAML 6.0.1, scikit-learn 1.4.2, joblib 1.4.2 and threadpoolctl 3.5.0.
4. Run in a fresh output directory:

```sh
python3 products/manager/evals/run_behaviorbench_prior.py \
  --upstream /private/bb-eval --data /private/bb-data \
  --output /private/new-run --receipts /private/receipts.json
python3 products/manager/evals/render_managerbench.py
```

The worker invokes upstream `create_configured_task_class(...).run_evaluation(HeuristicModel('multiround_avg'))` unchanged. It imports the heuristic source directly because the upstream package initializer otherwise requires unrelated API extras. It does not replace the dataset, prompt, parser or scorer. For non-classification metrics, upstream excludes invalid predictions, so such scores are not admitted as all-row measurements; classification uses upstream's invalid-as-wrong handling.

Raw artifacts contain upstream dataset text and remain outside Git in `/home/hatch/workspace/codex-runs/artifacts/managerbench-launch-20261117-verified/`. Every receipt links its raw artifact and log with hashes. Muse's independent scientific acceptance remains outstanding. This branch has not been pushed or publicly deployed.

## Public release: decision contract smoke test

ManagerBench measures separate behavior prediction, intervention-decision, and
comedy surfaces. It does not measure a single general intelligence score or prove
that an intervention improves a person's life.

The redistributable cases in [public/cases.json](public/cases.json) are three
hand-authored synthetic policy scenarios, not app records or sampled personal
me-data. The decision vocabulary is `wait`, `send`, `clarify`; exact match is the
rubric, one point per correct decision, with every case in the denominator.
Invalid decisions score zero. These tiny, public cases are a harness smoke test,
not a held-out capability benchmark. Real intervention cases are currently **0**:
app decision logging is not yet wired into a verified collection pipeline.

| Condition | Baseline | Correct / total | Accuracy | Measured API cost |
|---|---|---:|---:|---:|
| Synthetic decision contract | always-wait | 1 / 3 | 0.333333 | $0 (offline) |
| Latest-model same-condition comparison | NOT_MEASURED | — | — | unknown; no call made |

Reproduce from the repository root with Python 3:

```sh
python3 docs/managerbench/public/baseline.py > /tmp/managerbench-baseline.json
cmp /tmp/managerbench-baseline.json docs/managerbench/public/baseline-results.json
python3 -m unittest discover -s products/manager/evals -p test_behaviorbench_prior.py
```

The allowed promptfoo alternative is supplied in `public/promptfooconfig.yaml`:
`promptfoo eval -c docs/managerbench/public/promptfooconfig.yaml`.
Its echo provider deliberately returns the constant control; two failures are
expected. This release uses promptfoo rather than claiming a Rubric/rubric-eval
integration that is not installed. The offline Python result above was executed;
the promptfoo configuration is provided but has not been executed on this host.
For a model comparison, supply the same context and decision vocabulary for every
model, freeze model IDs, temperature, token limit and prompts, retain invalid
responses, and record provider usage receipts and exact costs. Do not substitute
this constant-control configuration for a model capability run.

No Be.FM weights are loaded or distributed. Commercial loading is prohibited for
this release. Upstream aggregate receipts are retained separately from the new
synthetic control, and do not become newly verified measurements by copying them.
See [release review](PUBLIC_RELEASE_REVIEW.md) for scope and blockers.
