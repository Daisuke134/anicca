ALTER TABLE practice_sync_consents
  ADD COLUMN training_revision INTEGER NOT NULL DEFAULT 0 CHECK (training_revision >= 0);
