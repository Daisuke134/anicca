"""R-14: read-only YouTube Live Chat adapter (liveChatMessages.list -> LiveChatMessage).

Shapes follow https://developers.google.com/youtube/v3/live/docs/liveChatMessages
and .../liveChatMessages/list (nextPageToken, pollingIntervalMillis, offlineAt).
"""
import unittest

from models.manager.simulation.youtube_live_chat_adapter import (
    LiveChatPoller,
    parse_list_response,
)
from models.manager.simulation.youtube_live_runner import YouTubeLiveProductionRunner

START = 1765497600.0  # 2025-12-12T00:00:00Z


def _msg(mid, text, sec, channel="UCviewer1", owner=False, mtype="textMessageEvent"):
    snippet = {"type": mtype, "publishedAt": f"2025-12-12T00:00:{sec:02d}Z"}
    if mtype == "textMessageEvent":
        snippet["displayMessage"] = text
        snippet["textMessageDetails"] = {"messageText": text}
    if mtype == "tombstone":
        snippet["deletedMessageId"] = text
    return {
        "kind": "youtube#liveChatMessage",
        "id": mid,
        "snippet": snippet,
        "authorDetails": {"channelId": channel, "displayName": "Viewer Name", "isChatOwner": owner},
    }


class ParseTest(unittest.TestCase):
    def test_text_messages_become_live_chat_messages_with_hashed_author(self):
        page = parse_list_response(
            {"nextPageToken": "p2", "pollingIntervalMillis": 3000,
             "items": [_msg("m1", "草", 5), _msg("m2", "wwww", 7, channel="UCviewer2")]},
            stream_start_epoch=START,
        )
        self.assertEqual([m.message_id for m in page.messages], ["m1", "m2"])
        self.assertEqual(page.messages[0].text, "草")
        self.assertAlmostEqual(page.messages[0].timestamp_sec, 5.0)
        self.assertTrue(page.messages[0].author_id.startswith("yt_"))
        self.assertNotIn("UCviewer1", page.messages[0].author_id)
        self.assertNotEqual(page.messages[0].author_id, page.messages[1].author_id)
        self.assertEqual(page.next_page_token, "p2")
        self.assertEqual(page.poll_after_sec, 3.0)
        self.assertFalse(page.offline)

    def test_owner_messages_and_non_text_events_are_skipped_tombstones_reported(self):
        page = parse_list_response(
            {"items": [_msg("m1", "hi from host", 1, owner=True),
                       _msg("m2", "", 2, mtype="superStickerEvent"),
                       _msg("m3", "m9", 3, mtype="tombstone"),
                       _msg("m4", "ok", 4)]},
            stream_start_epoch=START,
        )
        self.assertEqual([m.message_id for m in page.messages], ["m4"])
        self.assertEqual(page.deleted_ids, ("m9",))

    def test_poll_interval_has_a_floor_and_offline_is_detected(self):
        page = parse_list_response(
            {"pollingIntervalMillis": 100, "offlineAt": "2025-12-12T00:30:00Z", "items": []},
            stream_start_epoch=START,
        )
        self.assertEqual(page.poll_after_sec, 1.0)
        self.assertTrue(page.offline)


class PollerTest(unittest.TestCase):
    def test_poller_follows_page_tokens_dedupes_and_feeds_runner(self):
        pages = {
            None: {"nextPageToken": "a", "pollingIntervalMillis": 2000, "items": [_msg("m1", "草", 1)]},
            "a": {"nextPageToken": "b", "pollingIntervalMillis": 2000,
                  "items": [_msg("m1", "草", 1), _msg("m2", "wwww", 2)]},
            "b": {"nextPageToken": "c", "offlineAt": "2025-12-12T00:01:00Z", "items": [_msg("m3", "bye", 3)]},
        }
        calls, sleeps = [], []

        def fetch(page_token):
            calls.append(page_token)
            return pages[page_token]

        runner = YouTubeLiveProductionRunner()
        poller = LiveChatPoller(fetch, stream_start_epoch=START, sink=runner.ingest_message, sleep=sleeps.append)
        n = poller.run(max_polls=10)
        self.assertEqual(n, 3)
        self.assertEqual(calls, [None, "a", "b"])  # stops after offlineAt
        self.assertEqual(sleeps, [2.0, 2.0])
        self.assertEqual(sorted(poller.seen_ids), ["m1", "m2", "m3"])

    def test_tombstone_blocks_same_page_delivery_and_later_replay(self):
        deleted = _msg("gone", "question", 1)
        tombstone = {"id": "gone", "snippet": {"type": "tombstone"}}
        pages = {
            None: {"items": [deleted, tombstone], "nextPageToken": "next"},
            "next": {"items": [deleted, _msg("kept", "hello", 2)]},
        }
        page = parse_list_response(pages[None], stream_start_epoch=START)
        self.assertEqual(page.deleted_ids, ("gone",))
        self.assertEqual(page.messages, ())
        received = []
        poller = LiveChatPoller(pages.get, START, received.append, lambda _: None)
        self.assertEqual(poller.run(max_polls=2), 1)
        self.assertEqual([m.message_id for m in received], ["kept"])

    def test_poller_respects_max_polls(self):
        page = {"nextPageToken": "x", "pollingIntervalMillis": 1000, "items": []}
        poller = LiveChatPoller(lambda t: page, stream_start_epoch=START, sink=lambda m: None, sleep=lambda s: None)
        self.assertEqual(poller.run(max_polls=4), 0)
        self.assertEqual(poller.polls, 4)


if __name__ == "__main__":
    unittest.main()
