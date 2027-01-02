CREATE OR REPLACE VIEW practice_training_events AS
SELECT e.* FROM practice_events e
JOIN practice_sync_consents c ON c.user_id = e.user_id
WHERE e.training_consent AND c.training_enabled AND c.sync_enabled AND NOT e.is_test
  AND NOT EXISTS (
    SELECT 1 FROM practice_events cleared
    WHERE cleared.user_id = e.user_id AND cleared.local_day = e.local_day
      AND cleared.type = 'day_cleared'
      AND (cleared.seq >= e.seq OR cleared.started_at >= e.started_at
           OR cleared.time_source <> 'recorded' OR e.time_source <> 'recorded'
           OR e.is_backfill)
  );
