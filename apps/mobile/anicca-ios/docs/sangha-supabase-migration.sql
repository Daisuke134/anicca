-- Idempotent Supabase Postgres migration for Anicca Sit Together & Friend Streak check-ins.
-- Live sitting presence uses Supabase Realtime Presence (channel `sangha-sit-together`),
-- which requires zero database tables. This table stores minimal anonymous daily check-ins
-- keyed by random member_code (no email, no PII, no health/precept details).

create table if not exists public.sangha_checkins (
  member_code text not null check (member_code ~ '^[A-Z0-9]{4,12}$'),
  practice_day date not null,
  created_at timestamptz not null default now(),
  primary key (member_code, practice_day)
);

create index if not exists idx_sangha_checkins_day
  on public.sangha_checkins (practice_day, member_code);

alter table public.sangha_checkins enable row level security;

drop policy if exists "sangha_checkins_select_by_code" on public.sangha_checkins;
create policy "sangha_checkins_select_by_code"
  on public.sangha_checkins
  for select
  using (true);

drop policy if exists "sangha_checkins_insert_own_code" on public.sangha_checkins;
create policy "sangha_checkins_insert_own_code"
  on public.sangha_checkins
  for insert
  with check (member_code ~ '^[A-Z0-9]{4,12}$');
