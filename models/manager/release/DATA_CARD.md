# ManagerBench v2 and Manager M4 — data card

**Scope.** This is the source inventory, reproducibility record and
redistribution policy for the R-20 candidate. No participant records,
training corpus or public benchmark rows accompany this card. The model
experiments below used Psych-101. No final M4 input manifest is available.

## Sources and permitted scope

| Publisher and inspected release | Evidence and use | Distribution boundary |
| --- | --- | --- |
| Binz et al., [Psych-101](https://huggingface.co/datasets/marcelbinz/Psych-101/tree/611565c66395e2787cd7e3305149bb75dc138024) | Apache 2.0. Recorded choices in behavioral experiments. Used for choice prediction and the development training described in the [model card](MODEL_CARD.md). | Consider only records with documented provenance, rights and an applicable target. A participant's choice between arbitrary alternatives does not label a messaging decision. |
| Toubia et al., [Twin-2K-500](https://huggingface.co/datasets/LLM-Digital-Twin/Twin-2K-500/tree/bc081a8db3a6971ca43e6bfa1d35eb6a457aa7db) | CC BY 4.0. Inspected the question catalog for task fit. No use in the development training above is established. | Retain attribution. Exclude personal profiles and simulated responses from real public traces. |
| CyberAgent AI Lab, [MaMe-Re](https://github.com/CyberAgentAILab/mame-re/tree/9e6eb0b7cc313e5a20ee8f059c7a23566dd60439#license) | CC BY 4.0 applies to `context.csv`, `score.csv` and the `id` and `description` columns of `image.csv`. | Exclude manga images and the `text` dialogue column, which are governed separately. Withhold this entire source from the current public split because free-text prompts cannot prove column provenance. |

[Apache 2.0 §4](https://www.apache.org/licenses/LICENSE-2.0)
requires a copy of the license on redistribution, prominent change notices
on modified files, retention of applicable source notices and relevant
NOTICE attribution where supplied. Under [CC BY 4.0 §§2–4](https://creativecommons.org/licenses/by/4.0/legalcode.en),
credit the creators, retain supplied notices and source links, link the
license, indicate changes and preserve prior change indications. Do not
apply additional restrictions to the licensed material. The CC BY 4.0
designation in [mof.json](mof.json) covers this document and describes
the planned public compilation. It cannot relicense upstream material or
confer privacy, publicity or other rights the publisher does not hold.

## Input identity and sampling

The development run used `prompts_training.jsonl` at the Psych-101 revision
above. Its recorded SHA-256 matches the publisher's large-file metadata.
The two [Parquet exports](https://huggingface.co/datasets/marcelbinz/Psych-101/tree/44a187b8ef974ee8bfc2653bed5d1043063fc515/default/train)
were inspected separately. They have different byte representations.
The Twin catalog is under `question_catalog_and_human_response_csv/`.

| File | SHA-256 |
| --- | --- |
| Psych-101 prompts_training.jsonl | `7a370a94084acd6f73f20d6559214683cfadcab8a1f69e369df285ba75ccef01` |
| Psych-101 default/train/0000.parquet | `fb6fbd0068e5356be930d978c6aacf3362e36c35c9eda20c71858eaee145cc09` |
| Psych-101 default/train/0001.parquet | `fe36d0d879f835beb8cb6a2babdd8e0e435c8f44b4dbebfdbf6a8535958bba57` |
| Twin-2K-500 question_catalog.json | `e72e305f0c7c83bb990e97de4c0cf2c718ead18cc197239b7feeb354c9ac1bef` |

The `study-dev-v1` protocol separated studies before selection. It assigned
45,960 transcripts to training across 33 studies and 14,132 to development
across eight studies. After excluding 120 and 3,190 respectively, it
selected 1,000 training and 24 development examples. These counts describe
transcripts. They do not establish unique people or intervention outcomes.

A separate [choice prediction baseline](../eval/psych101_choice_bench.py)
(record SHA-256 `cff4a5b1d75af4091212dd3e15e44d44ddffdad0101ba6979dfb2ea2cd0b347e`)
sampled byte ranges of the JSONL, parsed 3,361 rows and evaluated 500 cases
from 13 experiments. Repeating the first choice predicted the final choice
in 37.8% of cases (bootstrap 95% interval 33.6–42.0%). That receipt
contains no model arm. Neither this baseline nor the development sample
provides a public ManagerBench v2 split.

## Public evaluation and exclusions

A case needs a genuine decision to send a message or pass. A screening
search across 60,092 Psych-101 transcripts matched 245 rows, all instances
of the word MESSAGE in a word-memory task. The same search across 256
Twin catalog entries found 17 transfer-of-money prompts. Neither finding
establishes eligible actions. This is a limited English vocabulary screen,
so other wording remains possible. It uses the following case-insensitive
pattern on the transcript text and the string representation of each
catalog entry.

```text
\b(message[s]?|e-?mails?|send|sent|notify|notification[s]?|texting|reminder[s]?|nudge[s]?)\b
```

The [release check](release_gate.py) requires at least 1,000 distinct real
cases in `benchmarks/managerbench/v2/cases.jsonl`. It checks source
declarations for Twin-2K-500 and Psych-101, the [case schema](../eval/benchmark_builder.py),
duplicate IDs and normalized prompts, redaction changes, synthetic flags
and sealed markers. Before inclusion, document each source revision, row
lineage, actual action label, transformations, attribution and right to
redistribute. Independently review prompts for identifiers and sensitive
content. Simple email and phone filters cannot certify anonymity.

Exclude synthetic fixtures, personal histories, production decisions,
training logs and the sealed L4 holdout. First-party evidence requires
consent, minimization and withdrawal handling. Keep individual records
under restricted access and publish only reviewed aggregates. The public
evaluation set and the separately sealed R-19 assessment serve different
purposes. Never fill one with examples from the other.
