CREATE TABLE IF NOT EXISTS practice_events (
  seq BIGSERIAL PRIMARY KEY,
  event_id UUID NOT NULL,
  user_id TEXT NOT NULL,
  type TEXT NOT NULL,
  local_day TEXT NOT NULL,
  started_at TIMESTAMPTZ(6) NOT NULL,
  time_source TEXT NOT NULL,
  duration_s INTEGER,
  day_duration_s INTEGER,
  day_deeds INTEGER,
  day_aware INTEGER,
  precept_harm BOOLEAN,
  precept_take BOOLEAN,
  precept_body BOOLEAN,
  precept_lie BOOLEAN,
  precept_cloud BOOLEAN,
  locale TEXT NOT NULL,
  app_version TEXT NOT NULL,
  build TEXT NOT NULL,
  distribution TEXT NOT NULL,
  is_backfill BOOLEAN NOT NULL DEFAULT false,
  is_test BOOLEAN NOT NULL DEFAULT false,
  training_consent BOOLEAN NOT NULL DEFAULT false,
  received_at TIMESTAMPTZ(6) NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE UNIQUE INDEX IF NOT EXISTS practice_events_user_id_event_id_key ON practice_events(user_id, event_id);
CREATE INDEX IF NOT EXISTS practice_events_user_id_local_day_seq_idx ON practice_events(user_id, local_day, seq);

CREATE TABLE IF NOT EXISTS practice_sync_consents (
  user_id TEXT PRIMARY KEY,
  consent_id UUID NOT NULL,
  sync_enabled BOOLEAN NOT NULL,
  training_enabled BOOLEAN NOT NULL DEFAULT false,
  policy_version TEXT NOT NULL,
  updated_at TIMESTAMPTZ(6) NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS practice_revoked_consents (
  user_id TEXT NOT NULL,
  consent_id UUID NOT NULL,
  revoked_at TIMESTAMPTZ(6) NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (user_id, consent_id)
);

CREATE OR REPLACE VIEW practice_training_events AS
SELECT e.* FROM practice_events e
JOIN practice_sync_consents c ON c.user_id = e.user_id
WHERE e.training_consent = true AND c.training_enabled = true
  AND c.sync_enabled = true AND e.is_test = false;
