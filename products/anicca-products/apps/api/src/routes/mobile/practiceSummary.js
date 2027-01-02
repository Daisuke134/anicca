export const sittingKinds = ['breath', 'body', 'feel', 'mind', 'kind', 'rest', 'just', 'sit', 'shared'];

function daysBefore(day, n) {
  const date = new Date(day + 'T00:00:00Z');
  date.setUTCDate(date.getUTCDate() - n);
  return date.toISOString().slice(0, 10);
}

function totals(days) {
  function sum(key) {
    const values = days.map(d => d[key]).filter(v => v !== null);
    return values.length ? values.reduce((a, b) => a + b, 0) : null;
  }
  return {
    days_recorded: days.length, meditation_seconds: sum('meditation_seconds'),
    timed_meditation_seconds: sum('timed_meditation_seconds'), meditation_count: sum('meditation_count'),
    good_deeds: sum('good_deeds'), awareness_count: sum('awareness_count'), awareness_seconds: null,
    precepts_kept: sum('precepts_kept'), precepts_answered: sum('precepts_answered'),
    nightly_review_days: days.filter(d => d.nightly_review).length
  };
}

function responses(sessions) {
  const result = {};
  for (const s of sessions) {
    const r = result[s.work_kind] ??= {
      completed_count: 0, interrupted_count: 0, completed_seconds: 0, interrupted_seconds: 0,
      response_opportunities: 0, sample_count: 0, measured_count: 0, early_count: 0, missed_count: 0, sum: 0
    };
    const status = s.completed ? 'completed' : 'interrupted';
    r[status + '_count']++;
    r[status + '_seconds'] += s.duration_s;
    if (s.response_opportunities === null) r.response_opportunities = null;
    else if (r.response_opportunities !== null) r.response_opportunities += s.response_opportunities;
    for (const ms of s.reaction_ms) {
      r.sample_count++;
      if (ms === null) r.missed_count++;
      else if (ms < 0) r.early_count++;
      else { r.measured_count++; r.sum += ms; }
    }
  }
  for (const r of Object.values(result)) {
    r.mean_ms = r.measured_count ? r.sum / r.measured_count : null;
    delete r.sum;
  }
  return result;
}

export async function ownerSummary(tx, userId, requestedDay) {
  // Keep the raw receipt count for sync clients, including test rows and clear markers.
  const row_count = await tx.practiceEvent.count({ where: { userId } });
  // The device sends a full journal snapshot with each change. Never sum edits.
  const rows = await tx.$queryRaw`
    WITH active AS (
      SELECT e.* FROM practice_events e
      JOIN practice_sync_consents c ON c.user_id = e.user_id AND c.sync_enabled
      WHERE e.user_id = ${userId} AND NOT e.is_test AND e.type <> 'day_cleared'
        AND NOT EXISTS (
          SELECT 1 FROM practice_events cleared
          WHERE cleared.user_id = e.user_id AND cleared.local_day = e.local_day
            AND cleared.type = 'day_cleared' AND NOT cleared.is_test
            AND (cleared.seq >= e.seq OR cleared.started_at >= e.started_at
                 OR cleared.time_source <> 'recorded' OR e.time_source <> 'recorded'
                 OR e.is_backfill)
        )
    ), ranked AS (
      SELECT *, row_number() OVER (
        PARTITION BY local_day, type = 'work_session'
        ORDER BY is_backfill, started_at DESC, seq DESC
      ) AS position,
      bool_or(type = 'nightly_review' AND NOT is_backfill) OVER (PARTITION BY local_day) AS reviewed
      FROM active
    )
    SELECT local_day, day_duration_s, day_deeds, day_aware, precept_harm, precept_take,
           precept_body, precept_lie, precept_cloud, reviewed, work_kind, duration_s, completed,
           reaction_ms, response_opportunities
    FROM ranked WHERE position = 1 OR type = 'work_session' ORDER BY local_day, seq`;
  const byDay = new Map();
  let day = null;
  for (const row of rows) {
    const { local_day, reviewed, work_kind, duration_s, completed, reaction_ms, response_opportunities, ...journal } = row;
    if (!byDay.has(local_day)) byDay.set(local_day, {
      local_day, meditation_seconds: null, timed_meditation_seconds: null, meditation_count: null,
      good_deeds: null, awareness_count: null, awareness_seconds: null,
      precepts_kept: null, precepts_answered: null, nightly_review: reviewed
    });
    const d = byDay.get(local_day);
    if (work_kind) {
      if (sittingKinds.includes(work_kind)) {
        d.meditation_count = (d.meditation_count ?? 0) + Number(completed);
        d.timed_meditation_seconds = (d.timed_meditation_seconds ?? 0) + (completed ? duration_s : 0);
      }
      continue;
    }
    if (requestedDay === local_day) day = { local_day, ...journal };
    const answers = [journal.precept_harm, journal.precept_take, journal.precept_body,
      journal.precept_lie, journal.precept_cloud].filter(x => x !== null);
    d.precepts_kept = answers.filter(Boolean).length;
    d.precepts_answered = answers.length;
    d.meditation_seconds = journal.day_duration_s;
    d.good_deeds = journal.day_deeds;
    d.awareness_count = journal.day_aware;
  }
  const all = [...byDay.values()];
  const lifetime = totals(all);
  const as_of = requestedDay ?? all.at(-1)?.local_day ?? null;
  const start = as_of && daysBefore(as_of, 13);
  const current = as_of && daysBefore(as_of, 6);
  const inRange = d => d.local_day >= start && d.local_day <= as_of;
  const days = all.filter(inRange);
  let streak = 0;
  while (as_of && byDay.get(daysBefore(as_of, streak))?.meditation_count > 0) streak++;
  return {
    row_count, day, days_recorded: all.length,
    lifetime: {
      meditation_seconds: lifetime.meditation_seconds, good_deeds: lifetime.good_deeds,
      awareness: lifetime.awareness_count, precept_review_days: all.filter(d => d.precepts_answered > 0).length
    },
    personalization: {
      as_of, days, meditation_streak_days: streak,
      current_7d: totals(days.filter(d => d.local_day >= current)),
      previous_7d: totals(days.filter(d => d.local_day < current)),
      response_times: responses(rows.filter(r => r.work_kind && inRange(r)))
    }
  };
}
