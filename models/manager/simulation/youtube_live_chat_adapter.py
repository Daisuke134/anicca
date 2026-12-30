"""R-14: read-only YouTube Live Chat adapter for the YouTube Live runner.

Turns a YouTube Data API ``liveChatMessages.list`` response into the
runner's ``LiveChatMessage`` objects and polls the chat the way the API asks:

* pass ``nextPageToken`` on the next call and wait ``pollingIntervalMillis``
  before it; stop once ``offlineAt`` appears
  (https://developers.google.com/youtube/v3/live/docs/liveChatMessages/list);
* only ``snippet.type == "textMessageEvent"`` carries
  ``textMessageDetails.messageText``; ``tombstone`` events report deletions
  (https://developers.google.com/youtube/v3/live/docs/liveChatMessages).

Privacy: the viewer's channel id is replaced by a SHA-256 prefix and the
display name is never kept, so receipts stay zero-PII. The stream owner's own
messages are skipped so the co-host never reacts to itself.

This module does no network I/O and holds no API key: the caller injects
``fetch(page_token) -> dict``. Going live (the 30-minute pilot) is a public
broadcast and stays a separate, confirmed step. Google recommends
``liveChatMessages.streamList`` to cut polling quota; a streaming fetch can
feed the same parser.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Callable

from models.manager.simulation.youtube_live_runner import LiveChatMessage

MIN_POLL_SEC = 1.0


@dataclass(frozen=True)
class ChatPage:
    messages: tuple[LiveChatMessage, ...]
    next_page_token: str | None
    poll_after_sec: float
    offline: bool
    deleted_ids: tuple[str, ...] = ()


def _epoch(iso: str) -> float:
    return datetime.fromisoformat(iso.replace("Z", "+00:00")).timestamp()


def hashed_author(channel_id: str) -> str:
    return "yt_" + hashlib.sha256(channel_id.encode("utf-8")).hexdigest()[:12]


def parse_list_response(resp: dict[str, Any], *, stream_start_epoch: float) -> ChatPage:
    messages: list[LiveChatMessage] = []
    deleted: list[str] = []
    for item in resp.get("items", []):
        snippet = item.get("snippet", {})
        author = item.get("authorDetails", {})
        mtype = snippet.get("type")
        if mtype == "tombstone":
            deleted_id = snippet.get("deletedMessageId") or item.get("id")
            if deleted_id:
                deleted.append(deleted_id)
            continue
        if mtype != "textMessageEvent" or author.get("isChatOwner"):
            continue
        text = (snippet.get("textMessageDetails") or {}).get("messageText") or ""
        if not text or not snippet.get("publishedAt"):
            continue
        messages.append(
            LiveChatMessage(
                message_id=item.get("id", ""),
                author_id=hashed_author(author.get("channelId", "")),
                text=text,
                timestamp_sec=_epoch(snippet["publishedAt"]) - stream_start_epoch,
            )
        )
    deleted_ids = set(deleted)
    interval = resp.get("pollingIntervalMillis")
    poll = max(MIN_POLL_SEC, (interval or 0) / 1000.0)
    return ChatPage(
        messages=tuple(m for m in messages if m.message_id not in deleted_ids),
        next_page_token=resp.get("nextPageToken"),
        poll_after_sec=poll,
        offline=bool(resp.get("offlineAt")),
        deleted_ids=tuple(deleted),
    )


@dataclass
class LiveChatPoller:
    fetch: Callable[[str | None], dict[str, Any]]
    stream_start_epoch: float
    sink: Callable[[LiveChatMessage], None]
    sleep: Callable[[float], None]
    seen_ids: set[str] = field(default_factory=set)
    polls: int = 0

    def run(self, max_polls: int) -> int:
        """Poll until offline or ``max_polls``; return how many new messages reached the sink."""
        token: str | None = None
        delivered = 0
        while self.polls < max_polls:
            page = parse_list_response(self.fetch(token), stream_start_epoch=self.stream_start_epoch)
            self.polls += 1
            self.seen_ids.update(page.deleted_ids)
            for m in page.messages:
                if m.message_id in self.seen_ids:
                    continue
                self.seen_ids.add(m.message_id)
                self.sink(m)
                delivered += 1
            if page.offline or self.polls >= max_polls:
                break
            token = page.next_page_token
            self.sleep(page.poll_after_sec)
        return delivered
