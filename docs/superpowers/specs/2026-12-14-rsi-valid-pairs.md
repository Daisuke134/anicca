# R-16 | Sim-to-real audit

Per the 14 December learning spec, no missing provenance counts as real. Count distinct normalized observations, never the same decision twice. Exclude ambiguous IDs, revoked consent and incomplete observation windows. Require finite predictions and outcomes on the same 0–1 scale. The 50-case minimum, MAE ≤0.15 and KL ≤0.08 can only be tightened. State which check failed.

For v2 journals reuse export_journal_cases to enforce consent and withdrawal. Select one surface and one policy version. Require an explicit declaration of the prediction target from the caller. Compare the chosen action only, including no_send. Never substitute engagement for missing participant benefit. Do not write any identifiers into reports. The low-level pair API expects previously consent-filtered pairs. This is an offline diagnostic only. No prompt updates, training or promotion.

## Keep measurement windows distinct

For participant_benefit the rating is anchored at assignment, even when a send was delivered later. The maturity requirement still applies, so this is not an ITT effect estimator. For post_exposure_benefit audit confirmed, mature sends only, using a rating no earlier than delivery within the original decision window. Never infer delivery from engagement or use an earlier rating, a no-send control, or an older export lacking the fields. Label the scope in the report. Do not infer an intervention effect from this selected population.
