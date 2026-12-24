"""Consent-gated learning store for chat logs (owner directive 2026-12-05).

Only requests that explicitly carry learning_consent=true may land here.
PII is masked before writing; when masking fails, nothing is stored
(fail closed). Retention is 180 days; rows older than that are purged on
every write. Deletion removes every row for the pseudonymous owner.
"""
import contextlib
import fcntl
import json
import os
import re
import time
import uuid

RETENTION_SECONDS = 180 * 24 * 3600  # 180 days (provisional, owner-approved)
MAX_TEXT = 2000
# What the person said after a reply: did they feel lighter, the same, or worse.
RELIEF_VALUES = ('better', 'same', 'worse')

_PATTERNS = [
    re.compile(r'[\w.+-]+@[\w-]+\.[\w.]+'),                       # email
    re.compile(r'\+?\d[\d\- ()]{8,}\d'),                          # phone-like
    re.compile(r'https?://\S+|www\.\S+'),                         # URLs
]


def mask(text):
    """Mask PII-ish strings. Returns None when masking itself fails."""
    if not isinstance(text, str):
        return None
    try:
        out = text[:MAX_TEXT]
        for p in _PATTERNS:
            out = p.sub('[MASKED]', out)
        return out
    except Exception:
        return None


class LearningStore:
    def __init__(self, path):
        self.path = path

    def _read(self):
        if not os.path.exists(self.path):
            return []
        rows = []
        with open(self.path, encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    rows.append(json.loads(line))
                except ValueError:
                    continue
        return rows

    @contextlib.contextmanager
    def _locked(self):
        # One read-modify-write at a time, across threads and processes,
        # so a concurrent write cannot replace another (first answer stands).
        with open(self.path + '.lock', 'a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(lock, fcntl.LOCK_UN)

    def _write(self, rows):
        tmp = self.path + '.tmp'
        with open(tmp, 'w', encoding='utf-8') as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + '\n')
        os.replace(tmp, self.path)

    def append(self, owner, message, reply, tags, at=None):
        """Store one exchange. Returns its sample id only when a row was written."""
        at = time.time() if at is None else at
        m = mask(message)
        r = mask(reply)
        if m is None or r is None or not owner:
            return False
        sample_id = uuid.uuid4().hex
        with self._locked():
            rows = [x for x in self._read()
                    if at - float(x.get('at', 0)) <= RETENTION_SECONDS]
            rows.append({'id': sample_id, 'owner': owner, 'message': m, 'reply': r,
                         'tags': sorted(tags or []), 'at': at})
            self._write(rows)
        return sample_id

    def record_outcome(self, owner, sample_id, relief, at=None):
        """Attach the person's own relief answer to one of their stored replies.

        Only the owner of the sample may label it, only once (the first answer
        stands), and only with a value in RELIEF_VALUES. Returns True when written.
        """
        if relief not in RELIEF_VALUES or not owner or not isinstance(sample_id, str):
            return False
        at = time.time() if at is None else at
        with self._locked():
            rows = [x for x in self._read()
                    if at - float(x.get('at', 0)) <= RETENTION_SECONDS]
            for row in rows:
                if row.get('id') == sample_id and row.get('owner') == owner:
                    if 'outcome' in row:
                        return False
                    row['outcome'] = {'relief': relief, 'at': at}
                    self._write(rows)
                    return True
        return False

    def delete(self, owner):
        with self._locked():
            rows = [x for x in self._read() if x.get('owner') != owner]
            self._write(rows)
        return True
