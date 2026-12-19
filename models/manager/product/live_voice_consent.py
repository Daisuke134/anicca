"""Separate, unmounted-by-default Live consent for the existing Manager SQLite store.

Callers must pass the same fresh-connection callable as the existing durable
Manager service. Only a server-authenticated pseudonym may select a row.
This is not a voice reservation, a provider entitlement, or a session watchdog.
"""
from contextlib import closing
import json
import re
import secrets
import sqlite3

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool

from .live_voice_broker import CONSENT_VERSION

_OWNER = re.compile(r'[a-f0-9]{64}')
_REVISION = re.compile(r'[a-f0-9]{32}')
_HEADERS = {'Cache-Control': 'private, no-store'}


class LiveVoiceConsentStore:
    """Store a current explicit decision and compare-and-swap revision per owner."""

    def __init__(self, connect):
        self._connect = connect
        with closing(self._connect()) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS live_voice_consent (
              owner TEXT PRIMARY KEY, version TEXT NOT NULL,
              granted INTEGER NOT NULL CHECK(granted IN (0, 1)),
              revision TEXT NOT NULL, updated_at TEXT NOT NULL)""")

    @staticmethod
    def _owner(owner):
        if not isinstance(owner, str) or not _OWNER.fullmatch(owner):
            raise ValueError('invalid authenticated owner')

    @staticmethod
    def _read(db, owner):
        return db.execute(
            'SELECT version, granted, revision FROM live_voice_consent WHERE owner=?',
            (owner,)).fetchone()

    @staticmethod
    def _view(row):
        return {'version': CONSENT_VERSION,
                'granted': row is not None and row[0] == CONSENT_VERSION and row[1] == 1,
                'revision': row[2] if row is not None else None}

    def read(self, owner):
        self._owner(owner)
        with closing(self._connect()) as db:
            return self._view(self._read(db, owner))

    def change(self, owner, version, granted, expected_revision):
        self._owner(owner)
        if (version != CONSENT_VERSION or type(granted) is not bool
                or (expected_revision is not None and (not isinstance(expected_revision, str)
                    or not _REVISION.fullmatch(expected_revision)))):
            raise ValueError('invalid explicit consent change')
        with closing(self._connect()) as db, db:
            db.execute('BEGIN IMMEDIATE')
            row = self._read(db, owner)
            if self._view(row)['revision'] != expected_revision:
                return None
            revision = secrets.token_hex(16)
            db.execute("""INSERT INTO live_voice_consent VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
              ON CONFLICT(owner) DO UPDATE SET version=excluded.version, granted=excluded.granted,
                revision=excluded.revision, updated_at=excluded.updated_at""",
                       (owner, version, int(granted), revision))
            return self._view((version, int(granted), revision))


def _decode_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('duplicate key')
        result[key] = value
    return result


def routes(store, subject):
    """Mount only with reviewed scope, lifecycle and production storage controls."""
    api = APIRouter()

    @api.get('/voice/live/consent')
    async def read_live_consent(request: Request):
        owner = await subject(request)
        try:
            return JSONResponse(await run_in_threadpool(store.read, owner), headers=_HEADERS)
        except (sqlite3.Error, ValueError):
            return JSONResponse({'error': 'Live audio consent unavailable'}, 503, headers=_HEADERS)

    @api.put('/voice/live/consent')
    async def write_live_consent(request: Request):
        owner = await subject(request)
        raw = bytearray()
        async for chunk in request.stream():
            if len(raw) + len(chunk) > 4096:
                return JSONResponse({'error': 'Invalid Live audio consent'}, 413, headers=_HEADERS)
            raw.extend(chunk)
        try:
            change = json.loads(raw, object_pairs_hook=_decode_pairs)
            if not isinstance(change, dict) or set(change) != {'version', 'granted', 'expected_revision'}:
                raise ValueError('invalid consent payload')
            result = await run_in_threadpool(store.change, owner, change['version'],
                                             change['granted'], change['expected_revision'])
        except (ValueError, RecursionError):
            return JSONResponse({'error': 'Invalid Live audio consent'}, 422, headers=_HEADERS)
        except sqlite3.Error:
            return JSONResponse({'error': 'Live audio consent unavailable'}, 503, headers=_HEADERS)
        if result is None:
            return JSONResponse({'error': 'Live audio consent changed'}, 409, headers=_HEADERS)
        return JSONResponse(result, headers=_HEADERS)

    return api
