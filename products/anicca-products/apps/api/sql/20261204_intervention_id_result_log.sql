-- #1406/#1411 minimal: assignment metadata on nudge_deliveries, outcome join key on nudge_events.
ALTER TABLE nudge_deliveries
  ADD COLUMN IF NOT EXISTS candidate_ids jsonb,
  ADD COLUMN IF NOT EXISTS chosen_id text,
  ADD COLUMN IF NOT EXISTS assigned_probability double precision,
  ADD COLUMN IF NOT EXISTS generator text,
  ADD COLUMN IF NOT EXISTS consent_scope text[] NOT NULL DEFAULT '{}';

ALTER TABLE nudge_events
  ADD COLUMN IF NOT EXISTS delivery_id uuid;

CREATE INDEX IF NOT EXISTS nudge_events_delivery_id_idx ON nudge_events (delivery_id);
