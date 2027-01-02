ALTER TABLE practice_events
  ADD COLUMN work_kind TEXT,
  ADD COLUMN completed BOOLEAN,
  ADD COLUMN reaction_ms JSONB,
  ADD COLUMN response_opportunities INTEGER;

-- Keep the original column order and types. Only totals may carry precept answers.
CREATE OR REPLACE VIEW practice_training_events AS
SELECT e.seq, e.event_id, e.user_id, e.type, e.local_day, e.started_at, e.time_source,
       e.duration_s, e.day_duration_s, e.day_deeds, e.day_aware,
       NULL::boolean AS precept_harm, NULL::boolean AS precept_take,
       NULL::boolean AS precept_body, NULL::boolean AS precept_lie, NULL::boolean AS precept_cloud,
       e.locale, e.app_version, e.build, e.distribution, e.is_backfill, e.is_test,
       e.training_consent, e.received_at, e.work_kind, e.completed, e.reaction_ms, e.response_opportunities,
       (SELECT count(*)::int FROM unnest(answers) x WHERE x) AS precepts_kept,
       (SELECT count(x)::int FROM unnest(answers) x) AS precepts_answered
FROM practice_events e
JOIN practice_sync_consents c ON c.user_id = e.user_id
CROSS JOIN LATERAL (SELECT ARRAY[e.precept_harm, e.precept_take, e.precept_body,
                                e.precept_lie, e.precept_cloud] AS answers) flags
WHERE e.training_consent AND c.training_enabled AND c.sync_enabled AND NOT e.is_test
  AND NOT EXISTS (
    SELECT 1 FROM practice_events cleared
    WHERE cleared.user_id = e.user_id AND cleared.local_day = e.local_day
      AND cleared.type = 'day_cleared' AND NOT cleared.is_test
      AND (cleared.seq >= e.seq OR cleared.started_at >= e.started_at
           OR cleared.time_source <> 'recorded' OR e.time_source <> 'recorded'
           OR e.is_backfill)
  );
