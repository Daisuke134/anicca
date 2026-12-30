"""Inspect only the offline simulator's Mixpanel 7.1 queue. Never export raw rows."""
import sqlite3
import sys
from pathlib import Path

EXPECTED = [
    "first.start", "first.hello", "first.breath0", "first.breath1", "first.drop",
    "first.worry", "first.worry_answer", "first.level", "first.level_answer",
    "first.heard", "first.promise",
]


def read_scenes(db):
    # MPDB strips punctuation from the offline test token REPLACE_ME.
    rows = db.execute("""
        SELECT json_extract(CAST(data AS TEXT), '$.properties.scene') AS scene
        FROM mixpanel_REPLACEME_events
        WHERE json_extract(CAST(data AS TEXT), '$.event') = 'elder_scene_viewed'
          AND json_extract(CAST(data AS TEXT), '$.properties.flow') = 'v13'
          AND scene GLOB 'first.*'
        ORDER BY id
    """)
    return [scene for scene, in rows]


if __name__ == "__main__":
    queue = Path(sys.argv[1]) / "Library/REPLACEME_MPDB.sqlite"
    try:
        with sqlite3.connect(queue.as_uri() + "?mode=ro", uri=True) as db:
            scenes = read_scenes(db)
    except sqlite3.Error:
        sys.exit("Offline Mixpanel queue unavailable")
    counts = " ".join(f"{name}={scenes.count(name)}" for name in EXPECTED)
    print(f"elder_scene_viewed ({sys.argv[2]}) SDK queue {counts}")
    if scenes != EXPECTED:
        sys.exit("First-minute scenes missing, repeated, unexpected or out of order")
