"""
speech.py: what people say in free mode. A small template grammar; every line is short enough
for a speech bubble. In LLM mode the model writes its own lines and these are the fallback.
"""
from __future__ import annotations

GREET = {
    "morning": ["Morning, {b}.", "Good morning, {b}.", "Up early, {b}?"],
    "day": ["Hello, {b}.", "{b}, how are the fields?", "Busy day, {b}?"],
    "evening": ["Evening, {b}.", "Long day, {b}.", "Good night soon, {b}."],
}
SEASON = {
    "spring": ["The wheat is coming up.", "Rain again. Good for the fields.", "Spring at last."],
    "summer": ["Hot one today.", "The fields look heavy.", "Good harvest weather."],
    "autumn": ["Winter is coming. Store up.", "Last harvest soon.", "The nights are longer."],
    "winter": ["Cold today.", "Nothing grows in this.", "How long can this winter last?"],
}
HUNGRY = ["I have no grain left.", "Can you spare a grain, {b}?", "My store is empty, {b}."]
GIVE = ["Here, take one.", "Take this, {b}.", "You need it more than me."]
REFUSE = ["Not today, {b}.", "I have barely enough.", "Ask someone else."]
THANKS = ["Thank you, {b}.", "I won't forget this, {b}."]
PITCH = ["We should {c}.", "{p} says we should {c}.", "Let's {c}, {b}.", "Will you {c} with us, {b}?"]
PROPOSE = ["Listen. From now on, let's {c}.", "Here's an idea: we {c}.", "What if we {c}?"]
AGREE = ["I'm in.", "Yes, let's.", "Good idea.", "Fine by me."]
DISAGREE = ["Not for me.", "Maybe not.", "I'll think about it."]
GOSSIP_BAD = ["Watch {x}. {r}", "Don't trust {x}.", "{x}? {r}"]
GOSSIP_GOOD = ["{x} is good to us.", "{x} helped me.", "You can count on {x}."]
REASONS_BAD = {
    "stole": "Took grain from {v}.",
    "dear": "Sells grain too dear.",
    "restday": "Works on rest days.",
    "notrade": "Trades when we said not to.",
    "freeride": "Takes but never gives.",
    "refused": "Wouldn't spare a grain.",
    "feud": "We don't speak.",
    "accused": "Blamed me for a theft.",
    "patch": "Grabs the ripe patches first.",
}
REASONS_GOOD = {"gave": "gave me grain", "welcomed": "welcomed me", "fair": "trades fair"}
FEUD = ["Keep away from me, {b}.", "I know what you did, {b}.", "Not you again, {b}."]
WELCOME = ["Welcome, {b}. Take this.", "Welcome to town, {b}.", "You'll like it here, {b}."]
ARRIVE = ["Hello. I'm {a}.", "Is there a house free?", "I walked a long way."]
MOURN = ["{d} would have liked this.", "We miss {d}.", "Rest well, {d}."]
SELL = ["{n} grain for {p} coins?", "Fresh grain, {p} a piece."]
TOO_DEAR = ["Too dear, {b}.", "{p} coins? No."]
FEAST = ["Eat, everyone.", "To the harvest.", "Pass the bread."]
SHARE = ["Grain for whoever needs it.", "Here, there's enough.", "Take what you need."]
PATCH = ["That was my patch, {b}.", "I was going for that, {b}.", "Again, {b}?"]
ACCUSE = ["Someone took my grain. {x}, was it you?", "{x} took my grain. I know it."]
DENY = ["It wasn't me.", "How dare you."]


def pick(rng, options, **kw) -> str:
    return rng.choice(options).format(**kw)
