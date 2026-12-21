"""
customs.py: the town's culture. A custom is a short rule, like "share grain at the well at dawn".

Each custom is three choices from a small grammar, plus an amount for the ones that move grain:

    do      what it asks for        share, gather, rest, no_trade, store, welcome, feast, mourn, greet
    when    when it applies          dawn, dusk, restday, marketday, winter, autumn, newcomer, death, always
    where   where it happens         well, square, market, granary, graveyard, home, anywhere

The town reads only these fields, so a custom always does what its words say, whoever made it up
(the free logic or a language model). Customs are proposed, spread from person to person, mutate
(a variant changes one field) and die when nobody keeps them.
"""
from __future__ import annotations

from dataclasses import dataclass, field

DOES = ("share", "gather", "rest", "no_trade", "store", "welcome", "feast", "mourn", "greet")
WHENS = ("dawn", "dusk", "restday", "marketday", "winter", "autumn", "newcomer", "death", "always")
WHERES = ("well", "square", "market", "granary", "graveyard", "home", "anywhere")

# which `when` and `where` fit each `do` (the first of each is the most typical)
FITS = {
    "share":    (("dawn", "dusk", "restday", "marketday", "winter"), ("well", "square", "market")),
    "gather":   (("dusk", "dawn", "restday", "marketday"), ("square", "well", "market")),
    "rest":     (("restday", "marketday"), ("home",)),
    "no_trade": (("restday", "dusk", "winter", "marketday"), ("market",)),
    "store":    (("autumn", "dusk", "marketday"), ("granary",)),
    "welcome":  (("newcomer",), ("anywhere",)),
    "feast":    (("restday", "marketday", "autumn"), ("square", "well", "market")),
    "mourn":    (("death",), ("graveyard",)),
    "greet":    (("always",), ("anywhere",)),
}
HAS_AMOUNT = ("share", "store", "welcome")

WHEN_WORDS = {"dawn": "at dawn", "dusk": "at dusk", "restday": "on rest days", "marketday": "on market days",
              "winter": "in winter", "autumn": "in autumn", "newcomer": "when a newcomer comes",
              "death": "when someone dies", "always": ""}
WHERE_WORDS = {"well": "at the well", "square": "in the square", "market": "at the market",
               "granary": "at the granary", "graveyard": "at the graveyard", "home": "at home", "anywhere": ""}


@dataclass
class Custom:
    id: int
    do: str
    when: str
    where: str
    amount: int = 1
    text: str = ""
    proposer: int | None = None       # person id, or None if it came from outside the town
    parent: int | None = None         # the custom it is a variant of
    born: int = 0                     # tick
    died: int | None = None
    peak: int = 0                     # most holders at once
    majority: bool = False            # held by more than half the town right now
    ever_majority: bool = False
    by_model: bool = False            # proposed by a language model

    @property
    def alive(self) -> bool:
        return self.died is None

    def key(self):
        return (self.do, self.when, self.where, self.amount if self.do in HAS_AMOUNT else 0)

    def label(self) -> str:
        return f"c{self.id}"


def describe(do: str, when: str, where: str, amount: int = 1) -> str:
    """The words of a custom, from its fields."""
    w, p = WHEN_WORDS[when], WHERE_WORDS[where]
    g = f"{amount} grain" if amount != 1 else "a grain"
    if do == "share":
        s = f"share grain {p} {w}"
    elif do == "gather":
        s = f"gather {p} {w}"
    elif do == "rest":
        s = f"rest from the fields {w}"
    elif do == "no_trade":
        s = f"close the market {w}"
    elif do == "store":
        s = f"bring {g} to the granary {w}"
    elif do == "welcome":
        s = f"give every newcomer {g}"
    elif do == "feast":
        s = f"feast {p} {w}"
    elif do == "mourn":
        s = f"gather at the graveyard {w}"
    else:
        s = "greet everyone we pass"
    return " ".join(s.split())


def valid(do, when, where) -> bool:
    if do not in FITS:
        return False
    whens, wheres = FITS[do]
    return when in whens and where in wheres


def coerce(do, when, where, amount=1):
    """Make a (possibly odd) proposal fit the grammar: keep what fits, replace what doesn't.
    Returns (do, when, where, amount) or None if `do` is unknown."""
    if do not in FITS:
        return None
    whens, wheres = FITS[do]
    when = when if when in whens else whens[0]
    where = where if where in wheres else wheres[0]
    try:
        amount = max(1, min(3, int(amount)))
    except (TypeError, ValueError):
        amount = 1
    return do, when, where, amount


def mutate(c: Custom, rng):
    """A variant of a custom: one field changed. Returns (do, when, where, amount)."""
    whens, wheres = FITS[c.do]
    options = []
    if len(whens) > 1:
        options.append("when")
    if len(wheres) > 1:
        options.append("where")
    if c.do in HAS_AMOUNT:
        options.append("amount")
    if not options:
        return None
    what = rng.choice(options)
    when, where, amount = c.when, c.where, c.amount
    if what == "when":
        when = rng.choice([w for w in whens if w != c.when])
    elif what == "where":
        where = rng.choice([w for w in wheres if w != c.where])
    else:
        amount = rng.choice([a for a in (1, 2, 3) if a != c.amount])
    return c.do, when, where, amount


@dataclass
class Window:
    """Whether a custom applies at a given tick, and the place it sends people to."""
    active: bool
    starts_in: int          # ticks until the next window opens (0 if open now)


def window(c: Custom, town) -> Window:
    """When each `when` applies. Hours are 0 to 23; town.day_of(tick), town.season_of(tick)."""
    t = town.tick
    h = town.hour
    day = town.day
    s = town.s
    def daily(h0, h1):
        if h0 <= h < h1:
            return Window(True, 0)
        return Window(False, (h0 - h) % 24)
    def on_day(pred, h0, h1):
        if pred(day) and h0 <= h < h1:
            return Window(True, 0)
        for k in range(0, 8):
            if pred(day + k):
                start = k * 24 + h0 - h
                if start > 0:
                    return Window(False, start)
        return Window(False, 999)
    if c.when == "dawn":
        return daily(s.dawn, s.dawn + 2)
    if c.when == "dusk":
        return daily(s.dusk, s.dusk + 2)
    if c.when == "restday":
        if c.do == "rest":
            return on_day(town.is_restday, 0, 24)
        if c.do == "no_trade":
            return on_day(town.is_restday, 0, 24)
        return on_day(town.is_restday, 11, 14)
    if c.when == "marketday":
        if c.do in ("rest", "no_trade"):
            return on_day(town.is_marketday, 0, 24)
        return on_day(town.is_marketday, 11, 14)
    if c.when == "winter":
        if town.season == "winter":
            if c.do in ("rest", "no_trade"):
                return Window(True, 0)
            return daily(s.dawn, s.dawn + 2)
        return Window(False, 999)
    if c.when == "autumn":
        if town.season == "autumn":
            if c.do == "feast":
                return daily(s.dusk, s.dusk + 2) if town.day % 4 == 3 else Window(False, 24)
            return daily(s.dusk, s.dusk + 2)
        return Window(False, 999)
    if c.when == "newcomer":
        return Window(t - town.last_arrival < 24, 0 if t - town.last_arrival < 24 else 999)
    if c.when == "death":
        # the day after a death, at dusk
        since = t - town.last_death
        if 24 <= since < 48:
            return daily(s.dusk, s.dusk + 2)
        return Window(False, 999)
    return Window(True, 0)                            # always
