-- #1406 acceptance 1: one delivery, assignment row + outcome row joined by delivery_id.
-- Usage: psql ... -v delivery_id='<uuid>' -f sql/20261204_delivery_outcome_join.sql
SELECT
  d.id                 AS delivery_id,
  d.profile_id         AS user_key,
  d.sent_at            AS ts_sent,
  d.lang               AS language,
  d.candidate_ids,
  d.chosen_id,
  d.assigned_probability,
  d.generator,
  d.consent_scope,
  e.id                 AS outcome_event_id,
  e.created_at         AS ts_event,
  e.subtype            AS kind,
  o.reward,
  o.signals
FROM nudge_deliveries d
LEFT JOIN nudge_events   e ON e.delivery_id = d.id
LEFT JOIN nudge_outcomes o ON o.nudge_event_id = e.id
WHERE d.id = :'delivery_id';
