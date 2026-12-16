"""A rolling quota shared by metered API workers on one persistent local disk."""
from contextlib import closing
from hashlib import sha256
import os
from pathlib import Path
import re
import sqlite3
from time import time_ns

_SECOND = 1_000_000_000
_WINDOW = 60 * _SECOND


class Access:
    def __init__(self):
        digests = {s.strip() for s in os.getenv("MANAGER_KEY_SHA256", "").split(",")}
        if not all(re.fullmatch(r"[0-9a-f]{64}", key) for key in digests):
            raise ValueError("MANAGER_KEY_SHA256 must contain full lowercase SHA-256 digests")
        self.limit = int(os.getenv("MANAGER_REQUESTS_PER_MINUTE", "60"))
        if not 1 <= self.limit <= 2**63 - 1:
            raise ValueError("MANAGER_REQUESTS_PER_MINUTE must be a positive signed 64-bit integer")
        self.ledger = os.getenv("MANAGER_USAGE_LOG")
        if not self.ledger or not self.ledger.strip():
            raise ValueError("MANAGER_USAGE_LOG is required for metered access")
        # Do not store the allowlist itself, bearer keys, or a truncated billing ID.
        self._buckets = {key: sha256(("quota:" + key).encode()).digest() for key in digests}
        ledger = self.ledger_path = Path(self.ledger).resolve()
        ledger.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        database = ledger.with_name(ledger.name + ".quota.sqlite3")
        try:
            os.close(os.open(database, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600))
        except FileExistsError:
            pass  # Another worker may have created it.
        # Opening in rw mode prevents accidentally creating a new window mid-run.
        self._uri = database.as_uri() + "?mode=rw"
        with closing(self._connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("CREATE TABLE IF NOT EXISTS admissions (bucket BLOB NOT NULL, at_ns INTEGER NOT NULL)")
            db.execute("CREATE INDEX IF NOT EXISTS bucket_time ON admissions(bucket, at_ns)")
            db.execute("CREATE INDEX IF NOT EXISTS expiry ON admissions(at_ns)")

    def _connect(self):
        return sqlite3.connect(self._uri, uri=True, timeout=2.0)

    def authorized(self, values: list[str]) -> str | None:
        if len(values) != 1:
            return None
        scheme, _, token = values[0].partition(" ")
        if scheme.lower() != "bearer" or not token or any(c.isspace() for c in token):
            return None
        digest = sha256(token.encode("utf-8")).hexdigest()
        return digest if digest in self._buckets else None

    def retry_after(self, digest: str) -> int:
        """Reserve one request, or return the seconds until a slot opens."""
        bucket = self._buckets[digest]
        with closing(self._connect()) as db, db:
            # Serialize the decision and the reservation, not the model call.
            db.execute("BEGIN IMMEDIATE")
            now = time_ns()
            db.execute("DELETE FROM admissions WHERE at_ns <= ?", (now - _WINDOW,))
            # The Nth newest admission determines the next free slot, even
            # after lowering the limit. An exact boundary is already expired.
            cutoff = db.execute(
                "SELECT at_ns FROM admissions WHERE bucket = ? ORDER BY at_ns DESC LIMIT 1 OFFSET ?",
                (bucket, self.limit - 1),
            ).fetchone()
            if cutoff is not None:
                remaining = cutoff[0] + _WINDOW - now
                return (remaining + _SECOND - 1) // _SECOND
            db.execute("INSERT INTO admissions(bucket, at_ns) VALUES (?, ?)", (bucket, now))
            return 0
