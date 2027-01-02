# Practice events server sync (1.15.31)

## Storage
The iOS app stores meditation, five precepts, good deeds, awareness, and completed nightly reviews in Railway PostgreSQL through Prisma. The production API is served by Daisuke134/anicca-manager-product, release/r02-api-0b2e0fe76bee; the same additive API change is applied there.

One practice_events row is stored per event. The server takes user_id from the verified token. TestFlight and App Store use the same bundle identifier and API. Signed-in users share their Apple account ID across both distributions. Guests use their installation ID, which remains when an update overwrites the app.

Each row also contains the resulting daily snapshot. The newest row for a local day gives that day's totals. Historical records did not store exact start times; their started_at is the beginning of the local day and time_source is local_day.

## Client
On first launch, the app queues existing local history once. Every later saved change is queued persistently and sent to /api/mobile/practice/events. Network restoration, foregrounding, and exponential backoff retry delivery. The unique (user_id, event_id) index prevents duplicates.

Users can turn off server storage in the menu, which deletes their server records. Model training is a separate setting and is off by default. Only consented, non-test rows appear in practice_training_events.

## API
Base: /api/mobile/practice
- POST /guest: practice-only guest token
- POST /consent: enable storage and set training consent
- POST /events: insert up to 100 events
- GET /?day=YYYY-MM-DD: daily and lifetime totals for the authenticated user
- DELETE /: delete records and revoke storage

## Verification
With a disposable local PostgreSQL database and the API dependencies installed:
~~~sh
cd products/anicca-products/apps/api
PRACTICE_TEST_DATABASE_URL=postgresql://127.0.0.1:5432/test node scripts/test-practice-sync.mjs
~~~
Privacy disclosure: docs/app-store/1.15.31-privacy-notes.md.
