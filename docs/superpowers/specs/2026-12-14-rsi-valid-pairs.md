# R-16 | Sim-to-real audit

Per the 14 December learning spec, no missing provenance counts as real. Count distinct normalized observations, never the same decision twice. Exclude ambiguous IDs, revoked consent and incomplete observation windows. Require finite predictions and outcomes on the same 0–1 scale. The 50-case minimum, MAE ≤0.15 and KL ≤0.08 can only be tightened. State which check failed.

For v2 journals reuse export_journal_cases to enforce consent and withdrawal. Select one surface and one policy version. Require an explicit declaration of the prediction target from the caller. Compare the chosen action only, including no_send. Never substitute engagement for missing participant benefit. Do not write any identifiers into reports. The low-level pair API expects previously consent-filtered pairs. This is an offline diagnostic only. No prompt updates, training or promotion.

## Keep measurement windows distinct

For participant_benefit the rating is anchored at assignment, even when a send was delivered later. The maturity requirement still applies, so this is not an ITT effect estimator. For post_exposure_benefit audit confirmed, mature sends only, using a rating no earlier than delivery within the original decision window. Never infer delivery from engagement or use an earlier rating, a no-send control, or an older export lacking the fields. Label the scope in the report. Do not infer an intervention effect from this selected population.

## Producer binding

A requested target cannot attest to the historical meaning of a score. Accept only one reviewed (surface, policy version, backend) and its single forecast definition. Require a non-fallback prediction, made at decision time, for the same target and scale, ending 1,800 seconds after assignment. Require a new version when changing the target. Exclude unregistered or conflicting rows before calibration without letting them hide duplicate IDs. Separate the count of unverified definitions. No real iOS producer is currently registered. Its deterministic assignment probability is not a forecast. The email-visit model uses a different task and horizon. Missing provenance cannot activate medium or slow updates. Positive fixture tests use an isolated registry.
The journal-level fast check also requires at least one verified, eligible pair. Drift alone cannot confirm the producer.

## Historical social replay

The society simulator audits one preselected reaction window per run (1h or 24h). Match a single locked intervention, object, surface, event and probability to a unique read in that window. Use the recorded send time as the replay decision boundary and the later ledger time as the availability boundary. On X, require the recorded publication timestamp and measure the reaction window from publication, never from queueing. The legacy reaction label includes any like. It is a post-level proxy, never proof of the author's response, individual benefit, a control arm or strict Twin replay. Keep unrelated 48h commercial outcomes out of the social fit.

At each decision, the calibrator and the expanding same-surface mean may see only outcomes already recorded strictly before the decision. Report MAE against that mean on identical eligible cases, coverage without prior history, and mean Bernoulli KL from the proposed probabilities to the original ones in nats. Exclude unresolved, conflicting, unlinked and out-of-window records. Empty measurements stay null. Keep the original simulation when the replay lacks 50 comparable cases, fails the MAE or drift limit, or fails to improve on both the original and the historical mean. No replay authorizes a live update. Simulated comparisons stay separate from measured outcomes.

For separate commercial 48-hour reply replay, retain a positive reply resolved strictly after creation even when it arrives early. Reject premature negative outcomes. Make either label available only after both resolution and the full 48-hour window so early positives cannot bias interim decisions.
