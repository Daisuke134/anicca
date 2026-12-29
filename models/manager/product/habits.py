"""Per-subject habit ontology and storage.

Until purpose-specific, revocable consent exists, POST /manager/twin rejects
habit_signals before inference or profile writes. Answers alone remain supported.
POST /manager/learning/delete must erase the authenticated subject's configured
standalone habit record even after key removal, alongside learning and twin data.
"""
from contextlib import closing
from pathlib import Path
import hashlib
import json
import re
import os
import sqlite3
import time
import threading
import urllib.request
from http.client import HTTPException

HABIT_KIND = 'habit_ontology'
MAX_HABITS = 50
MAX_SIGNALS = 3
MAX_SIGNAL_TEXT = 2000

SYSTEM = (
    'You extract behavioural habits for a person from their own words in a habit-support app. '
    'Return ONLY a JSON object: {"habits":[{"label":"...","detail":"...","confidence":0.0}]}. '
    'label is a short habit name (<=80 chars); detail is one short sentence of evidence or context; '
    'confidence is 0..1, your calibrated certainty that this is a recurring habit. '
    "Write label and detail in the same language as the person's text and the provided locale. "
    'Only include habits directly evidenced in the text; never invent, never give generic advice, '
    'never output a habit that contradicts the text. If nothing is evidenced return {"habits":[]}.'
)


def parse_habits(raw):
    if not isinstance(raw, str):
        return None
    text = re.sub(r'<think>.*?(?:</think>|$)', '', raw, flags=re.S | re.I).strip()
    text = re.sub(r'^```(?:json)?\s*|\s*```$', '', text.strip())
    try:
        data = json.loads(text)
    except (TypeError, ValueError):
        match = re.search(r'\{.*\}', text, flags=re.S)
        if not match:
            return None
        try:
            data = json.loads(match.group(0))
        except (TypeError, ValueError):
            return None
    items = data.get('habits') if isinstance(data, dict) else None
    if not isinstance(items, list):
        return None
    out = []
    for item in items[:10]:
        if not isinstance(item, dict):
            continue
        label = str(item.get('label') or '').strip()[:80]
        if not label:
            continue
        detail = str(item.get('detail') or '').strip()[:240] or None
        try:
            confidence = float(item.get('confidence'))
        except (TypeError, ValueError):
            confidence = None
        if confidence is not None:
            confidence = max(0.0, min(1.0, confidence))
        out.append({'label': label, 'detail': detail, 'confidence': confidence})
    return out


def habit_id(label):
    return hashlib.sha1(label.strip().lower().encode('utf-8')).hexdigest()[:12]


def merge_habits(existing, inferred, *, source, locale, model, now):
    merged = {}
    for item in existing or []:
        if isinstance(item, dict) and isinstance(item.get('label'), str) and item['label'].strip():
            merged[item['label'].strip().lower()] = dict(item)
    stamp = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(now))
    for item in inferred or []:
        key = item['label'].strip().lower()
        prev = merged.get(key)
        row = {
            'id': habit_id(item['label']),
            'label': item['label'],
            'detail': item.get('detail'),
            'confidence': item.get('confidence'),
            'source': source,
            'inferred_at': stamp,
            'locale': locale,
            'model': model,
        }
        if prev and prev.get('detail') and not row.get('detail'):
            row['detail'] = prev['detail']
        if prev and prev.get('confidence') is not None and row.get('confidence') is None:
            row['confidence'] = prev['confidence']
        merged[key] = row
    ordered = sorted(merged.values(),
                     key=lambda r: (r.get('confidence') or 0.0, r.get('inferred_at') or ''),
                     reverse=True)
    return ordered[:MAX_HABITS]


def erase_habits(habits, store_path, subject):
    if habits is not None:
        habits.delete(subject)
        return
    # The model key can be removed after the standalone database was created.
    path = Path(str(store_path) + '.habits.sqlite').absolute()
    try:
        path.stat()
    except FileNotFoundError:
        return
    with closing(sqlite3.connect(path.as_uri() + '?mode=rw', uri=True)) as db, db:
        db.execute("DELETE FROM habits WHERE subject = ?", (subject,))


class HabitStore:
    """Per-subject habit ontology stored in stdlib SQLite (no mem0/qdrant dependency)."""

    def __init__(self, path):
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        self._lock = threading.Lock()
        self._conn = sqlite3.connect(path, check_same_thread=False)
        with self._lock:
            self._conn.execute(
                "CREATE TABLE IF NOT EXISTS habits ("
                "subject TEXT PRIMARY KEY, data TEXT NOT NULL, updated_at REAL NOT NULL)")
            self._conn.commit()

    def get(self, subject):
        with self._lock:
            row = self._conn.execute(
                "SELECT data FROM habits WHERE subject = ?", (subject,)).fetchone()
        if not row:
            return []
        try:
            data = json.loads(row[0])
        except (TypeError, ValueError):
            return []
        return data if isinstance(data, list) else []

    def save(self, subject, habits):
        with self._lock:
            self._conn.execute(
                "INSERT INTO habits(subject, data, updated_at) VALUES (?, ?, ?) "
                "ON CONFLICT(subject) DO UPDATE SET data = excluded.data, updated_at = excluded.updated_at",
                (subject, json.dumps(habits, sort_keys=True, ensure_ascii=False), time.time()))
            self._conn.commit()
        return habits

    def delete(self, subject):
        with self._lock, self._conn:
            self._conn.execute("DELETE FROM habits WHERE subject = ?", (subject,))


class HabitInference:
    def __init__(self, base_url, model, api_key=None, timeout=20, store=None):
        self.base_url = base_url.rstrip('/')
        self.model = model
        self.api_key = api_key
        self.timeout = timeout
        self.store = store

    def list(self, subject):
        if self.store is not None:
            return self.store.get(subject)
        if self._twin is not None:
            return self._twin.habits(subject)
        return []

    def delete(self, subject):
        if self.store is not None:
            self.store.delete(subject)

    _twin = None

    def _complete(self, prompt):
        headers = {'Content-Type': 'application/json'}
        if self.api_key:
            headers['Authorization'] = 'Bearer ' + self.api_key
        body = json.dumps({
            'model': self.model,
            'messages': [{'role': 'system', 'content': SYSTEM}, {'role': 'user', 'content': prompt}],
            'max_tokens': 1200,
            'temperature': 0.2,
        }).encode()
        request = urllib.request.Request(self.base_url + '/chat/completions', data=body, headers=headers)
        with urllib.request.urlopen(request, timeout=self.timeout) as resp:
            payload = json.loads(resp.read())
        return payload['choices'][0]['message']['content']

    def infer(self, signals):
        parts = []
        for signal in signals[:MAX_SIGNALS]:
            if not isinstance(signal, dict):
                continue
            source = str(signal.get('source') or 'text')[:20]
            locale = str(signal.get('locale') or '')[:20]
            text = str(signal.get('text') or '').strip()[:MAX_SIGNAL_TEXT]
            if text:
                parts.append('[%s | locale=%s] %s' % (source, locale, text))
        if not parts:
            return None, None
        prompt = "Person's own words:\n" + '\n'.join(parts)
        first = signals[0] if signals and isinstance(signals[0], dict) else {}
        locale = str(first.get('locale') or '')[:20]
        for _ in range(2):
            try:
                raw = self._complete(prompt)
            except (OSError, HTTPException, ValueError, TypeError, KeyError, IndexError):
                continue
            inferred = parse_habits(raw)
            if inferred is not None:
                return inferred, locale
        return None, None

    def infer_and_store(self, twin, subject, signals):
        inferred, locale = self.infer(signals)
        if inferred is None:
            return None
        if self.store is not None:
            existing = self.store.get(subject)
        elif twin is not None:
            existing = twin.habits(subject)
        else:
            existing = []
        first = signals[0] if signals and isinstance(signals[0], dict) else {}
        merged = merge_habits(existing, inferred,
                              source=str(first.get('source') or 'text')[:20],
                              locale=locale, model=self.model, now=time.time())
        if self.store is not None:
            self.store.save(subject, merged)
        elif twin is not None:
            twin.save_habits(subject, merged)
        return merged
