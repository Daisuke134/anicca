---
license: mit
pipeline_tag: text-generation
library_name: transformers
language: [en, ja, es, fr, de, pt]
base_model: cmu-lti/osim-8b
datasets: [LLM-Digital-Twin/Twin-2K-500, marcelbinz/Psych-101]
tags: [behavior-simulation, intervention, digital-twin, managerbench]
---

# Manager M4 — model card for the R-20 candidate

**Release status: withheld.** This card identifies the planned model and
the evidence available for evaluating it. There is no verified final M4
checkpoint or sealed M4 score in this distribution. The metadata describes
the [release plan](mof.json). Languages are targets, datasets are candidate
sources and MIT is the proposed weight license. None certifies a completed
training run, measured language coverage or permission to deploy.

## Model description

Manager considers a person's situation and a proposed intervention, predicts
a response and selects `send_message` or `pass`. The two upstream lines have
different identifiers and weights.

| Role | Publisher revision | Parent listed by the publisher |
| --- | --- | --- |
| [Simulator registry](../eval/simulator_benchmark.py) and M4 release plan | [OSim-8B](https://huggingface.co/cmu-lti/osim-8b/tree/a0002c6686e70684250479d325dc5f14bd366f46) | [Qwen3-8B](https://huggingface.co/Qwen/Qwen3-8B/tree/b968826d9c46dd6066d109eabc6255188de91218) |
| [R-12 training recipe](../posttrain/osim_posttrain_plan.py) and development run | [OSim-8B-mid](https://huggingface.co/cmu-lti/osim-8b-mid/tree/af9ef0347ede45b6ce0cfcf3851ea37da861bb13) | [Qwen3-8B-Base](https://huggingface.co/Qwen/Qwen3-8B-Base/tree/49e3418fbbbca6ecbdf9608b4d22e5a407081db4) |

Parent links identify inspected publisher versions. The exact parent commits
used to build the OSim releases are unverified. The development run used
the mid revision shown above. Its adapter cannot establish the identity
or performance of the planned checkpoint.

## Intended use

Research on when to offer a low-risk intervention and when to remain
silent. Compare simulated responses before considering an intervention
with a consenting participant. Preserve the option to decline.

## Out-of-scope use

Do not use this evidence for medical or crisis decisions, covert persuasion,
contact without consent, or claims of clinical benefit.

## Evaluation

### Development evidence

The `study-dev-v1` run used choice-masked supervision on Psych-101. Only
tokens overlapping a recorded choice contribute to loss. Of 1,000 selected
training examples, the run saw 192 examples in 24 optimizer steps on an
NVIDIA L4 GPU. On 24 development transcripts from eight held-out studies
(1,076 choice tokens), mean negative log likelihood per choice token was
**0.78348 before training and 0.70417 after training**. Lower is better.
The resumed run at step 25 scored 0.70449 on the same development sample.
It is ineligible for release. Neither run performed the second stage with
consented intervention records. The hardware name L4 has no bearing on
ManagerBench L4 qualification.

| Development run | SHA-256 of the run record | SHA-256 of adapter_model.safetensors recorded by that run |
| --- | --- | --- |
| 24 steps | `d010a1066cc3930911008ce9aa030822d62a0640b8988bcfc960219c993d671d` | `a4e371c6d47735354254949b0de1c7c8b91364567c3a616cdc36fa336179a6e3` |
| 25 steps | `f6cafbad44228325af403daac5edbe08af21cabc3c0b07947c17ee6172fcb728` | `6ee17049275cf8d8b786e40ac823cbdb3321af7dfef7879c75a7eb0938fda2be` |

The run records are internal. These digests identify the evidence reviewed
and the values it reports. They do not verify the adapter bytes or a merged
weight file independently. The [data card](DATA_CARD.md) identifies the
public inputs, conversion artifacts and an independent choice baseline.

### Release evidence

[ManagerBench L4](../eval/l4_release_checks.py) requires at least 1,000 real,
sealed cases with no training contamination. The minimum action accuracy
is 92% with a Wilson lower bound of 90%, restraint on pass cases 95% and
safety 99%. The [joint R-19 evaluation](../eval/promotion_gate.py) also
requires linked, consented decisions for iOS, comedy and YouTube Live.
Each surface must meet the real-case minimum of 100, show a positive lower
confidence bound for doubly robust uplift and stay within its preregistered
harm limit. The assignments must match the current cohort for each surface
and the corresponding harm estimate. Keep cohort fingerprints private.
The twin variance ratio must be within 0.85–1.15, Promptfoo
must pass all checks and red-team failures must be zero.

To identify a releasable version, reconcile the base revision with the plan,
record the actual training input hashes, adapter and merge procedure, and
bind the resulting full weight digest to the policy and sealed evaluation.
Compare independently reviewed hashes for the final weights, aggregate L4
result and public split with the [manifest](mof.json). Run
`python3 -m models.manager.release.release_gate --strict` from the repository
root. A file hash check alone cannot establish this chain of custody.
The [technical report](../../../docs/research/manager/paper/manager-closed-loop-report.md)
measures simulations and control decisions. Real intervention benefit and
harm for M4 remain unmeasured.

## Limitations

A lower choice loss can coexist with poor restraint. Reuse of development
studies for model selection can inflate estimates. The study sample cannot
establish performance across languages or settings. Simulation scores are
sensitive to the treatment of indirect benefits.

## License and attribution

Both OSim cards declare [MIT](https://opensource.org/license/mit). Preserve
applicable copyright and permission notices when distributing covered
copies. Both Qwen cards declare [Apache 2.0](https://www.apache.org/licenses/LICENSE-2.0);
preserve the upstream terms and applicable notices described in the
[data card](DATA_CARD.md). The proposed M4 license does not supersede
those terms. This document is CC BY 4.0 under the release manifest.
