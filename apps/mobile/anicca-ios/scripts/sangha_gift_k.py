"""Count observed referrals in one complete Mixpanel JSONL export on stdin."""
import json
import re
import sys
from collections import defaultdict

LIFETIME_MS = 14 * 86400 * 1000
SHARES = {"weekly_card_shared", "sangha_gift_shared"}


def measure(rows):
    senders = defaultdict(dict)
    opens = defaultdict(list)
    joins = []
    for row in rows:
        event = row.get("event")
        p = row.get("properties", {})
        if (p.get("app_id") != "ai.anicca.app.ios" or p.get("app_environment") != "production"
                or p.get("flow") != "v13" or p.get("ran_test_build") is not False or p.get("validation_sha")):
            continue
        user, code, when = p.get("distinct_id"), p.get("referral_code"), p.get("event_timestamp")
        if not isinstance(user, str) or not user.strip() or type(when) is not int or when < 0:
            continue
        if not isinstance(code, str) or not re.fullmatch("[ABCDEFGHJKMNPQRSTUVWXYZ23456789]{10}", code):
            continue
        if event in SHARES:
            owners = senders[code]
            owners[user] = min(when, owners.get(user, when))
        elif event == "sangha_gift_opened":
            opens[code, user].append(when)
        elif event == "sangha_gift_joined":
            joins.append((code, user, when))

    sharers = {user for owners in senders.values() for user in owners}
    joined = set()
    for code, user, when in joins:
        owners = senders.get(code, {})
        if len(owners) != 1 or user in owners:
            continue
        sent = next(iter(owners.values()))
        if any(sent <= opened <= when <= opened + LIFETIME_MS for opened in opens[code, user]):
            joined.add(user)
    return {"sharers": len(sharers), "joined": len(joined),
            "k": len(joined) / len(sharers) if sharers else None}


if __name__ == "__main__":
    print(json.dumps(measure(json.loads(line) for line in sys.stdin if line.strip())))
