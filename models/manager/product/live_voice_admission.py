"""Isolated SQLite Live voice admission and stop work, not a provider watchdog.

Use a fresh connection to the same durable Manager SQLite as Live consent.
No default budget, remote shutdown, settlement, or production wiring exists.
Do not use this class as GatedLiveVoice's complete controls implementation.
"""
from contextlib import closing, contextmanager
from dataclasses import dataclass
import math
import secrets
import time

from .live_voice_broker import CONSENT_VERSION, Lease, VoiceError, _MAX_SECONDS, _provider_id
from .live_voice_consent import LiveVoiceConsentStore, _REVISION


@dataclass(frozen=True)
class VoiceBudget:
    account_microusd: int
    global_microusd: int
    attempt_microusd: int

    def __post_init__(self):
        v = (self.account_microusd, self.global_microusd, self.attempt_microusd)
        if (any(type(n) is not int or not 0 < n <= (1 << 63) - 1 for n in v)
                or not self.attempt_microusd <= self.account_microusd <= self.global_microusd):
            raise ValueError('explicit bounded Live budget required')


@dataclass(frozen=True)
class PendingStop:
    reference: str
    provider_id: str | None
    reason: str


_INACTIVE_GRANT = """NOT EXISTS (
    SELECT 1 FROM live_voice_consent c
    WHERE c.owner = live_voice_reservation.owner AND c.granted = 1
      AND c.version = live_voice_reservation.version
      AND c.revision = live_voice_reservation.revision)"""


class LiveVoiceAdmission:
    def __init__(self, connect, policy, *, now=time.time):
        if type(policy) is not VoiceBudget:
            raise VoiceError(503)  # No inferred provider pricing or approved exposure.
        self._connect, self._policy, self._clock = connect, policy, now
        with self._txn() as db:
            # The explicit Live consent adapter must already exist on this same store.
            db.execute('SELECT revision FROM live_voice_consent LIMIT 0')
            db.execute("""CREATE TABLE IF NOT EXISTS live_voice_budget (
                id INTEGER PRIMARY KEY CHECK(id=1), account INTEGER NOT NULL,
                global INTEGER NOT NULL, attempt INTEGER NOT NULL)""")
            db.execute("""CREATE TABLE IF NOT EXISTS live_voice_reservation (
                reference TEXT PRIMARY KEY, owner TEXT NOT NULL, version TEXT NOT NULL,
                revision TEXT NOT NULL, expires REAL NOT NULL, amount INTEGER NOT NULL,
                state TEXT NOT NULL CHECK(state IN ('reserved','starting','bound','cancelled','stop_needed')),
                provider_id TEXT UNIQUE, reason TEXT)""")
            db.execute("""CREATE INDEX IF NOT EXISTS live_voice_reservation_owner
                ON live_voice_reservation(owner, state)""")
            # Commit the stop/cancel transition in the same transaction as a
            # change of consent. A scanner is needed for deadlines, not to make
            # accepted withdrawal durable.
            db.execute("""CREATE TRIGGER IF NOT EXISTS live_voice_consent_change_stops
                AFTER UPDATE OF revision ON live_voice_consent
                WHEN OLD.revision != NEW.revision
                BEGIN
                  UPDATE live_voice_reservation
                    SET state=CASE WHEN state='reserved' THEN 'cancelled' ELSE 'stop_needed' END,
                        reason='consent_changed'
                    WHERE owner=OLD.owner AND revision=OLD.revision
                      AND state IN ('reserved','starting','bound');
                END""")
            expected = (policy.account_microusd, policy.global_microusd, policy.attempt_microusd)
            db.execute('INSERT OR IGNORE INTO live_voice_budget VALUES (1,?,?,?)', expected)
            if db.execute('SELECT account, global, attempt FROM live_voice_budget WHERE id=1').fetchone() != expected:
                raise VoiceError(503)  # Existing policy may not be silently replaced by another worker.

    @contextmanager
    def _txn(self):
        with closing(self._connect()) as db, db:
            db.execute('BEGIN IMMEDIATE')
            yield db

    def _now(self):
        now = self._clock()
        if type(now) not in (int, float) or not math.isfinite(now):
            raise VoiceError(503)
        return now

    @staticmethod
    def _refresh(db, now):
        # A never-admitted attempt cannot have created provider exposure. A
        # started attempt remains charged against the reserve, even without ID.
        for states, target in (("'reserved'", 'cancelled'), ("'starting','bound'", 'stop_needed')):
            db.execute(f"""UPDATE live_voice_reservation
                SET state=?, reason=CASE WHEN expires <= ? THEN 'deadline' ELSE 'consent_changed' END
                WHERE state IN ({states}) AND (expires <= ? OR {_INACTIVE_GRANT})""",
                       (target, now, now))

    @staticmethod
    def _lookup(db, lease):
        if (type(lease) is not Lease or not isinstance(lease.reference, str)
                or not _REVISION.fullmatch(lease.reference)
                or type(lease.expires_at) not in (int, float) or not math.isfinite(lease.expires_at)):
            return None
        return db.execute("""SELECT state, provider_id FROM live_voice_reservation
                             WHERE reference=? AND expires=?""",
                          (lease.reference, lease.expires_at)).fetchone()

    def reserve(self, owner, version, max_seconds):
        LiveVoiceConsentStore._owner(owner)
        if version != CONSENT_VERSION:
            raise VoiceError(403)
        if type(max_seconds) is not int or not 0 < max_seconds <= _MAX_SECONDS:
            raise VoiceError(503)
        result = None
        denial = 403
        with self._txn() as db:
            now = self._now()
            self._refresh(db, now)
            grant = LiveVoiceConsentStore._read(db, owner)
            if grant is not None and grant[0] == version and grant[1] == 1:
                busy = db.execute("""SELECT 1 FROM live_voice_reservation
                    WHERE owner=? AND state!='cancelled' LIMIT 1""", (owner,)).fetchone()
                account = db.execute("""SELECT COALESCE(SUM(amount),0)
                    FROM live_voice_reservation WHERE state!='cancelled' AND owner=?""", (owner,)).fetchone()[0]
                total = db.execute("""SELECT COALESCE(SUM(amount),0)
                    FROM live_voice_reservation WHERE state!='cancelled'""").fetchone()[0]
                amount = self._policy.attempt_microusd
                denial = 429
                if (not busy and account + amount <= self._policy.account_microusd
                        and total + amount <= self._policy.global_microusd):
                    result = Lease(secrets.token_hex(16), now + max_seconds)
                    db.execute("""INSERT INTO live_voice_reservation
                        VALUES (?,?,?,?,?,?,'reserved',NULL,NULL)""",
                               (result.reference, owner, version, grant[2], result.expires_at, amount))
        if result is None:
            raise VoiceError(denial)
        return result

    def begin(self, lease):
        """Single-use startup transition; refusal never creates remote exposure."""
        with self._txn() as db:
            self._refresh(db, self._now())
            row = self._lookup(db, lease)
            if row is None or row[0] != 'reserved':
                return False
            db.execute('UPDATE live_voice_reservation SET state=? WHERE reference=?',
                       ('starting', lease.reference))
            return True

    def record_provider(self, lease, provider_id):
        """Persist a server-verified exact ID, never interpret as an armed watchdog."""
        if not _provider_id(provider_id):
            raise VoiceError(502)
        with self._txn() as db:
            self._refresh(db, self._now())
            row = self._lookup(db, lease)
            if row is None or row[0] not in {'starting', 'bound', 'stop_needed'}:
                raise VoiceError(403)
            if row[1] is not None and row[1] != provider_id:
                raise VoiceError(409)
            db.execute('UPDATE live_voice_reservation SET provider_id=?, state=? WHERE reference=?',
                       (provider_id, 'stop_needed' if row[0] == 'stop_needed' else 'bound', lease.reference))

    def pending(self):
        """Own-state durable queue scan; None provider_id means unresolved start."""
        with self._txn() as db:
            self._refresh(db, self._now())
            rows = db.execute("""SELECT reference, provider_id, reason FROM live_voice_reservation
                WHERE state='stop_needed' ORDER BY expires, reference""").fetchall()
            return [PendingStop(*row) for row in rows]
