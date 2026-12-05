"""Consent-gated learning store for chat logs (owner directive 2026-12-05).

Only requests that explicitly carry learning_consent=true may land here.
PII is masked before writing; when masking fails, nothing is stored
(fail closed). Retention is 180 days; rows older than that are purged on
every write. Deletion removes every row for the pseudonymous owner.
"""
import json
import os
import re
import time

RETENTION_SECONDS = 180 * 24 * 3600  # 180 days (provisional, owner-approved)
MAX_TEXT = 2000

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

    def _write(self, rows):
        tmp = self.path + '.tmp'
        with open(tmp, 'w', encoding='utf-8') as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + '\n')
        os.replace(tmp, self.path)

    def append(self, owner, message, reply, tags, at=None):
        """Store one exchange. Returns True only when a row was written."""
        at = time.time() if at is None else at
        m = mask(message)
        r = mask(reply)
        if m is None or r is None or not owner:
            return False
        rows = [x for x in self._read()
                if at - float(x.get('at', 0)) <= RETENTION_SECONDS]
        rows.append({'owner': owner, 'message': m, 'reply': r,
                     'tags': sorted(tags or []), 'at': at})
        self._write(rows)
        return True

    def delete(self, owner):
        rows = [x for x in self._read() if x.get('owner') != owner]
        self._write(rows)
        return True
