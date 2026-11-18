# Choice records

Reuse the app's existing `DecisionPointStore` and `ManagerBenchCase`; no second journal. The epsilon-greedy selector now snapshots the exact ranked eligible IDs alongside its already-computed probability. `delivery_id` identifies the frozen situation/decision context, `stimulus.message_id` is the chosen word, `stimulus.candidate_ids` is the candidate set, and `decision_point_at`/`policy_version` are captured at assignment. Outcomes still join by person + delivery and retain unknown values.

The private app container stores `Application Support/Anicca/managerbench-cases.jsonl`. After an authorized device-container export:

```sh
python3 products/manager/evals/choice_export.py --input /private/path/managerbench-cases.jsonl --output /private/path/choices.jsonl
```

The converter validates every row before writing, refuses to overwrite, and produces a mode-0600 file. Do not commit device exports. Missing legacy candidate sets are rejected rather than inferred. Export does not constitute consent for training or public data release. No production cases were collected in this task.

## Existing branch compatibility and limitation

The requested manager-wiring directory is absent here; its preserved branch `codex/manager-wiring` at `02e7076e9` was read without modification. It adds a separate server decision journal with candidates already present. This change touches no Manager API/service or feed files. The one shared recorder file has changes in separate methods from that branch's outcome forwarding.

The current feed labels user scrolling through a deterministic ranked deck as uniform random selection (`1/candidateCount`). That is not a measured propensity. Such `home_deck` rows are rejected by the exporter and left as local evidence, not presented as randomized intervention data. Server-side Manager decisions require a separate adapter after that branch lands; this exporter handles the current local selector journal only.

Validation: Python exporter tests passed (5 cases); Swift roundtrip/conflicting-candidate XCTest added but not run on this Linux host (no Swift/Xcode). Real device collection and iOS build remain NOT_VERIFIED.
