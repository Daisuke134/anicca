"""Single-process admission control for the metered Manager API."""
from collections import deque
from hashlib import sha256
from math import ceil
import os
import re
from threading import Lock
from time import monotonic


class Access:
    def __init__(self):
        digests = {s.strip() for s in os.getenv("MANAGER_KEY_SHA256", "").split(",")}
        if not all(re.fullmatch(r"[0-9a-f]{64}", key) for key in digests):
            raise ValueError("MANAGER_KEY_SHA256 must contain full lowercase SHA-256 digests")
        self.limit = int(os.getenv("MANAGER_REQUESTS_PER_MINUTE", "60"))
        if self.limit < 1:
            raise ValueError("MANAGER_REQUESTS_PER_MINUTE must be positive")
        self.ledger = os.getenv("MANAGER_USAGE_LOG")
        if not self.ledger or not self.ledger.strip():
            raise ValueError("MANAGER_USAGE_LOG is required for metered access")
        self._requests = {key: deque() for key in digests}
        self._lock = Lock()

    def authorized(self, values: list[str]) -> str | None:
        if len(values) != 1:
            return None
        scheme, _, token = values[0].partition(" ")
        if scheme.lower() != "bearer" or not token or any(c.isspace() for c in token):
            return None
        digest = sha256(token.encode("utf-8")).hexdigest()
        return digest if digest in self._requests else None

    def retry_after(self, digest: str) -> int:
        """Reserve one request, or return the seconds until a slot opens."""
        with self._lock:
            now = monotonic()
            times = self._requests[digest]
            while times and times[0] <= now - 60:
                times.popleft()
            if len(times) >= self.limit:
                return ceil(60 - (now - times[0]))
            times.append(now)
            return 0
