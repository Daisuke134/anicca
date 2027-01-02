# Anicca iOS API Server

Backend API server for Anicca iOS app, deployed on Railway.

## Setup

1. Install dependencies:
   ```bash
   npm install
   ```

2. Create `.env` file:
   ```
   DATABASE_URL=postgresql://...
   OPENAI_API_KEY=...
   MEM0_API_KEY=...
   REVENUECAT_REST_API_KEY=...
   ```

3. Run locally:
   ```bash
   npm run dev:railway
   ```

## Deployment (Railway)

Railway auto-deploys from the `dev` branch.

### Prisma Migration (Important!)

For **existing databases**, run the following command before first deploy:

```bash
npx prisma migrate resolve --applied 0_init
```

This marks the baseline migration as already applied (since tables already exist).

For **new databases**, migrations run automatically via `prisma migrate deploy`.

## API Endpoints

### Mobile API (`/api/mobile/`)
- `/profile` - User profile CRUD
- `/entitlement` - Subscription status
- `/account` - Account management (deletion)
- `/nudge` - Nudge generation and feedback

### Admin API (`/api/admin/`)
- `/tiktok` - TikTok post management
- `/hook-candidates` - Hook candidate CRUD
- `/trigger-nudges` - Manual cron trigger

## Deprecated Endpoints (v1.6.0)

The following endpoints return `410 Gone`:
- `/api/mobile/behavior`
- `/api/mobile/feeling`
- `/api/mobile/daily_metrics`
- `/api/mobile/sensors`
- `/api/mobile/user-type`
- `/api/mobile/realtime`

These were removed as they were not called by the iOS app.

## Practice training boundary

The practice_training_events view requires the authenticated owner's current
sync and training grant, training permission at ingestion, and non-test data.
A day_cleared event is never a training example. For that owner and local day,
exclude all events through the latest clear, including on existing databases.
An identical retry keeps its original sequence. After a clear, use only
non-backfill events both received and recorded strictly after every clear of
that day. A tie or day-only timestamp on either side cannot prove ordering.
Preserve the sync journal, other owners, other days and personal reads.

### Practice training revision

POST /api/mobile/practice/consent and /events accept an optional top-level
training_revision (integer 0 through 2147483647). Scope it to the authenticated
owner and consent_id (canonical UUID, independent of letter case). Initial state is 0, OFF. A deliberate training switch
increments the revision, including the first ON. Persist that revision with
each queued event batch. Never upgrade old events to a newer grant.

* /consent responds with sync, effective training and training_revision.
  An older explicit revision or ON at the current OFF revision returns HTTP
  409 with {"error":"stale_training_consent","training_revision":0}
  (the number is the current revision). A revoked consent_id still returns
  consent_revoked. Same revision and state is idempotent.
* OFF at the same revision or without a revision can withdraw a grant. Advance
  once when switching OFF, saturating at the maximum (no further ON under
  that ID). A revisionless ON cannot grant training. It retains the current
  state. Missing training defaults to OFF. A new ID starts from OFF.
* Invalidate prior training eligibility on withdrawal, grant replacement or
  a newer ON that may skip a withdrawal. Keep personal events and their text.
  The owner lock covers version checks, grant writes and invalidation.
* /events retains normal personal sync and its accepted IDs. Only an explicit
  positive matching revision on a currently enabled grant may train, subject
  to the existing per-event permission and test exclusions. A missing, old,
  future or zero revision saves personal data only. Retries of an existing
  event never change its original eligibility. Existing rows are not backfilled.

Account deletion can leave a disabled current ID without a revocation row.
Before replacing it, persist that ID in the owner's revocation set under the
same transaction lock. A DELETE for a different ID must not displace it.
