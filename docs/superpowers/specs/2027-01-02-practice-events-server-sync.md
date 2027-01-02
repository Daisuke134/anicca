# Practice events server sync (1.15.34)

## Storage
The iOS app stores meditation, five precepts, good deeds, awareness, and completed nightly reviews in Railway PostgreSQL through Prisma. The production API is served by Daisuke134/anicca-manager-product, release/r02-api-0b2e0fe76bee; the same additive API change is applied there.

One practice_events row is stored per event. The server takes user_id from the verified token. TestFlight and App Store use the same bundle identifier and API. Signed-in users share their Apple account ID across both distributions. Guests use their installation ID, which remains when an update overwrites the app.

Each row also contains the resulting daily snapshot. The newest row for a local day gives that day's totals. Historical records did not store exact start times; their started_at is the beginning of the local day and time_source is local_day.

## Client
On first launch, the app queues existing local history once. Every later saved change is queued persistently and sent to /api/mobile/practice/events. Network restoration, foregrounding, and exponential backoff retry delivery. The unique (user_id, event_id) index prevents duplicates.

The dāna log remains on the device. Compare only the server-backed fields of each day when migrating or sending changes. A day containing only dāna produces no server event. Clearing its last server-backed field still emits one day_cleared event without erasing the local dāna history.

Each owner has one delivery path. Only the event queue sends practice records for server storage. Preserve all eight integer fields of the optional daily plan, including zeroes on days without a record. Compute the progress dictionary separately to keep Swift type checking bounded. The optional daily plan has its own request and is outside this storage transport. No second snapshot of old days goes to the legacy Manager endpoint when training is enabled. After each token lookup, including a 401 refresh, the app rechecks the current owner and saved consent before sending. If the user changes the storage or training choice, the queue discards the prepared request and reads the new state. A pending deletion takes precedence. Training can only apply to events recorded with permission. A withdrawal clears that flag on queued events, even if training is turned on again.

Sitting time and noticing counts use the same session owner and generation check at the end of a practice. An account switch cannot move either record to the new account. This applies to both solo and shared sittings. Shared completion, rejoicing, and daily check-in require the same owner and generation at action time. An outstanding lookup of friends must not write its result into a replacement board.

Users can turn off server storage in the menu, which queues deletion of their server records. An offline deletion waits until that owner can authenticate again. Another account never sends the deletion. Model training is a separate setting and is off by default. Only consented, non-test rows appear in practice_training_events.

## API
Base: /api/mobile/practice
- POST /guest: practice-only guest token
- POST /consent: enable storage and set training consent
- POST /events: insert up to 100 events
- GET /?day=YYYY-MM-DD: daily and lifetime totals for the authenticated user
- DELETE /: delete records and revoke storage

### Training consent ordering

Keep the training revision with the owner and consent ID in the stored queue.
Personal storage starts ON with disclosure. Training starts OFF at revision zero. Increment on each deliberate toggle
and send training_revision with both consent and event batches. Never grant
from a legacy unversioned value. On withdrawal make all queued records
permanently ineligible for training, even if the user later opts back in.
A delayed token refresh or acknowledgement only applies to the same version,
owner and storage session. A grant revision cannot exceed 2147483647.
Withdrawal remains possible at that limit.

A stale_training_consent conflict fences training, preserves personal sync
and its queue, and sends OFF at the reported revision before sending events.
A new grant requires a deliberate opt-in. Do not retry conflicts in a tight
loop. A revoked storage consent still disables that storage session. Deploy the
version-aware API first. Verify persistence, withdrawal across retries, old
acknowledgements, legacy queues and stale conflicts with isolated test data.

## Verification
With a disposable local PostgreSQL database and the API dependencies installed:
~~~sh
cd products/anicca-products/apps/api
PRACTICE_TEST_DATABASE_URL=postgresql://127.0.0.1:5432/test node scripts/test-practice-sync.mjs
~~~
Privacy disclosure: docs/app-store/1.15.31-privacy-notes.md.
