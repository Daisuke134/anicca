"""
town.py: a small town where a dozen people live together and make up a culture.

One tick is one hour. People get hungry, tired and lonely. They harvest the fields, eat, trade at
the market, talk, gossip, steal when desperate, and keep customs: short rules that someone proposed
and others took up (customs.py). Who they trust moves with what they see and hear. Newcomers walk
in on the east road; people die of hunger or old age, or leave when nobody trusts them.

What each person decides comes from a mind (minds.py): the free logic, or a language model every
few turns. The town only executes plans, so both kinds of mind live by the same rules.

    from town import Town, Settings
    town = Town(seed=1, settings=Settings())
    while True:
        vitals = town.step()           # one hour; events land in town.events, speech in town.said
"""
from __future__ import annotations

import math
import random
from collections import deque
from dataclasses import asdict, dataclass, field

import customs as cu
import speech as sp

# ------------------------------------------------------------------ the map
# . grass   T tree   ~ river   = bridge   , road   F field   H home   W well
# S square  M market G granary  + graveyard. People walk anywhere except trees, river and the well.
MAP = [
    "TTTT..TTT.T...TTTT.T~~TT",
    "T.+++..H............~~.T",
    "T.+++........FFFFFF.~~..",
    ".....H..H....FFFFFF.~~TT",
    "T............FFFFFF.~~.T",
    ".H...........FFFFFF.~~..",
    "..........W..FFFFFF.~~.T",
    "T..H..............H.~~..",
    "....................~~TT",
    ".H.......SSSSS......~~.T",
    "......GG.SSSSS..H...~~..",
    "......GG.SSSSS,,,,,,==,,",
    ".H.......SSSSS......~~..",
    "T........SSSSS.MMM..~~.T",
    "...H...........MMM.H~~TT",
    "T...................~~..",
    ".FFFFFF.........H...~~.T",
    ".FFFFFF..H...H......~~..",
    ".FFFFFF.............~~TT",
    ".FFFFFF.........FFF.~~.T",
    "TFFFFFF..H...H..FFF.~~..",
    "................FFF.~~.T",
    "TT..TTT...TT......T.~~TT",
    "TTTTT.TT.TTTT..TTTTT~~TT",
]
W, H = len(MAP[0]), len(MAP)
BLOCKED = set("T~W")
PLACES = {"well": (10, 6), "square": (11, 11), "market": (16, 13), "granary": (6, 10),
          "graveyard": (3, 1), "gate": (23, 11)}
SEASONS = ("spring", "summer", "autumn", "winter")

NAMES = ["Ada", "Bram", "Cora", "Dov", "Edda", "Finn", "Greta", "Hiro", "Ines", "Juno", "Kofi", "Lena",
         "Mei", "Nadia", "Otto", "Priya", "Quinn", "Rosa", "Sven", "Tariq", "Uma", "Vera", "Wren", "Ximena",
         "Yusuf", "Zara", "Amir", "Bea", "Chen", "Dara", "Emeka", "Fatma", "Goran", "Hana", "Ivo", "Jonas",
         "Kaia", "Luca", "Milo", "Nils", "Oona", "Pablo", "Ravi", "Sami", "Tove", "Ugo", "Vik", "Wen",
         "Yara", "Zeb", "Lior", "Noor"]
TRAITS = ("generosity", "sociability", "conformity", "curiosity", "diligence", "temper")
TRAIT_WORDS = {"generosity": ("tight-fisted", "generous"), "sociability": ("solitary", "sociable"),
               "conformity": ("independent", "traditional"), "curiosity": ("set in their ways", "curious"),
               "diligence": ("idle", "hard-working"), "temper": ("calm", "hot-headed")}
N_COLORS = 16
# activity codes for the snapshots (render.py draws them)
ACTS = ["idle", "walk", "sleep", "home", "work", "sell", "buy", "talk", "gather", "share", "feast", "mourn",
        "store", "take", "steal", "give", "rest", "leave", "welcome"]


@dataclass
class Settings:
    """Every number of the world. Change any with  live.py --set name=value"""
    people: int = 10               # founders
    max_people: int = 16           # one per house
    start_hour: int = 6            # tick 0 is dawn of day 0
    wake: int = 5
    dawn: int = 6                  # "at dawn" = 6:00 to 8:00
    work_from: int = 8
    work_to: int = 17
    dusk: int = 18                 # "at dusk" = 18:00 to 20:00
    bedtime: int = 22
    season_days: int = 8           # a year is four seasons
    week: int = 7
    restday: int = 6               # day % week == restday
    marketday: int = 3
    speed: int = 3                 # tiles walked per hour
    hunger: float = 1 / 36         # food lost per hour
    grain_food: float = 0.6        # food from one grain
    tire: float = 1 / 18           # rest lost per waking hour
    sleep_gain: float = 1 / 5      # rest gained per hour asleep
    lonely: float = 1 / 40         # social lost per hour
    starve_hours: int = 48         # hours at zero food before death
    growth: tuple = (0.0056, 0.0080, 0.0052, 0.0)    # crop growth per hour: spring, summer, autumn, winter
    frost: float = 0.004           # crop lost per hour in winter
    harvest: int = 2               # grain from one ripe field tile
    store_cap: int = 24            # grain a house can hold
    price: float = 2.0             # starting price of a grain, in coins
    newcomers: float = 0.12        # chance per day that someone arrives (not in winter)
    propose: float = 0.05          # how readily people propose customs
    trust_noise: float = 0.15      # spread of the founders' first opinions of each other
    old_age: tuple = (62.0, 84.0)  # lifespan range, in years
    year_days_age: int = 32        # days per year of age (one town year)

    def as_dict(self):
        return asdict(self)


@dataclass
class Person:
    id: int
    name: str
    color: int
    traits: dict
    home: tuple
    x: int
    y: int
    age: float                         # years, at arrival
    lifespan: float                    # years
    arrived: int                       # tick
    food: float = 0.8
    rest: float = 0.8
    social: float = 0.6
    health: float = 1.0
    grain: int = 0
    coins: int = 0
    trust: dict = field(default_factory=dict)      # other id -> -1..1
    reasons: dict = field(default_factory=dict)    # other id -> why (speech.REASONS_*)
    memory: deque = field(default_factory=lambda: deque(maxlen=8))
    customs: dict = field(default_factory=dict)    # custom id -> satisfaction (-1..1)
    heard: dict = field(default_factory=dict)      # custom id -> tick last considered
    done: dict = field(default_factory=dict)       # custom id -> window already kept
    plan: dict | None = None
    act: str = "idle"
    status: str = "alive"                          # alive, dead, left
    ended: int | None = None
    cause: str = ""
    last_propose: int = -10_000
    llm_next: int = 0
    starving: bool = False
    leaving: bool = False
    seen: dict = field(default_factory=dict)       # (other id, reason) -> day it was last held against them
    stolen_from: list = field(default_factory=list)  # (thief id, amount, tick) not yet discovered
    proposed: int = 0
    given: int = 0
    received: int = 0

    def t(self, name):
        return self.traits[name]

    def describe(self) -> str:
        """The two strongest traits, in words."""
        ranked = sorted(TRAITS, key=lambda k: -abs(self.traits[k] - 0.5))[:2]
        return ", ".join(TRAIT_WORDS[k][self.traits[k] > 0.5] for k in ranked)

    def remember(self, tick, text):
        self.memory.append((tick, text))


def gini(values) -> float:
    v = sorted(max(0.0, x) for x in values)
    n, total = len(v), sum(v)
    if n < 2 or total <= 0:
        return 0.0
    cum = sum((i + 1) * x for i, x in enumerate(v))
    return (2 * cum) / (n * total) - (n + 1) / n


class Town:
    def __init__(self, seed: int = 1, settings: Settings | None = None, mind=None):
        from minds import FreeMind
        self.seed = seed
        self.s = settings or Settings()
        self.rng = random.Random(seed)
        self.mind = mind or FreeMind()
        self.tick = 0
        self.fields = {(x, y): round(self.rng.random() * 0.95, 3)
                       for y, row in enumerate(MAP) for x, ch in enumerate(row) if ch == "F"}
        self.homes = [(x, y) for y, row in enumerate(MAP) for x, ch in enumerate(row) if ch == "H"]
        self.spots = {
            "well": [(x, y) for y in range(4, 9) for x in range(8, 13) if self.walkable(x, y)
                     and max(abs(x - 10), abs(y - 6)) in (1, 2)],
            "square": [(x, y) for y in range(9, 14) for x in range(9, 14)],
            "market": [(x, y) for y in range(12, 16) for x in range(14, 19) if self.walkable(x, y)],
            "granary": [(5, 10), (5, 11), (8, 10), (8, 11), (6, 12), (7, 12), (6, 9), (7, 9)],
            "graveyard": [(x, y) for y in range(0, 4) for x in range(1, 6) if self.walkable(x, y)],
        }
        self.people: dict[int, Person] = {}
        self.customs: dict[int, cu.Custom] = {}
        self.granary = 0
        self.price = self.s.price
        self.events: list = []          # (tick, kind, msg, data): live.py writes them to log.jsonl
        self.said: list = []            # this tick's speech: dicts for talk.jsonl
        self.graves: list = []          # [person id, tick]
        self.feuds: dict = {}           # (a, b) with a < b -> tick it started
        self.circles: list = []         # groups of mutual friends
        self.last_arrival = -10_000
        self.last_death = -10_000
        self.messages = 0
        self.trades = 0
        self.records = {"gathering": 3, "granary": 9, "wealth": 0.0, "population": self.s.people,
                        "custom_days": 0}
        self.totals = {"arrivals": 0, "deaths": 0, "left": 0, "proposed": 0, "trades": 0, "thefts": 0,
                       "messages": 0, "feuds": 0}
        self._dist: dict = {}
        self.harvested: dict = {}       # field tile -> (person id, tick) of the last harvest
        self.next_id = 0
        for _ in range(self.s.people):
            self.add_person(founder=True)
        self.event("born", f"a town of {len(self.living())} people begins at dawn, in spring",
                   people=[p.id for p in self.living()])
        for p in self.living():
            self.event("founder", f"{p.name}, {self.age_of(p):.0f}, {p.describe()}, with {p.grain} grain "
                       f"and {p.coins} coins", who=p.id)
        self.season_start()

    def __getstate__(self):                   # state.pkl: skip caches that rebuild themselves
        state = dict(self.__dict__)
        state["_dist"] = {}
        state.pop("last", None)
        return state

    # ------------------------------------------------------------- time
    @property
    def hours(self):
        return self.tick + self.s.start_hour

    @property
    def hour(self):
        return self.hours % 24

    @property
    def day(self):
        return self.hours // 24

    @property
    def season(self):
        return SEASONS[(self.day // self.s.season_days) % 4]

    @property
    def year(self):
        return self.day // (4 * self.s.season_days) + 1

    def is_restday(self, day):
        return day % self.s.week == self.s.restday

    def is_marketday(self, day):
        return day % self.s.week == self.s.marketday

    def night(self, h=None):
        h = self.hour if h is None else h
        return h >= self.s.bedtime or h < self.s.wake

    def when(self) -> str:
        return f"day {self.day}, {self.hour:02d}:00, {self.season}"

    def until_hour(self, h):
        return self.tick + ((h - self.hour) % 24 or 24)

    # ------------------------------------------------------------- people
    def living(self) -> list[Person]:
        return [p for p in self.people.values() if p.status == "alive"]

    def by_name(self, name: str) -> Person | None:
        name = (name or "").strip().lower()
        for p in self.living():
            if p.name.lower() == name or (name and p.name.lower().startswith(name.split()[0])):
                return p
        return None

    def add_person(self, founder=False) -> Person | None:
        free = [h for h in self.homes if all(p.home != h for p in self.living())]
        if not free:
            return None
        rng = self.rng
        used = {p.name for p in self.people.values()}
        initials = {p.name[0] for p in self.living()}
        names = [n for n in NAMES if n not in used and n[0] not in initials] or \
                [n for n in NAMES if n not in used] or [f"Person {self.next_id}"]
        name = names[rng.randrange(len(names))] if founder else rng.choice(names)
        used_colors = [p.color for p in self.living()]
        last_used = {}
        for p in self.people.values():
            last_used[p.color] = max(last_used.get(p.color, -1), p.id)
        color = min((c for c in range(N_COLORS) if c not in used_colors),
                    key=lambda c: (last_used.get(c, -1), c), default=self.next_id % N_COLORS)
        home = free[rng.randrange(len(free))]
        traits = {k: round(min(1, max(0, rng.betavariate(2, 2))), 3) for k in TRAITS}
        if founder:
            x, y = home
            age = rng.uniform(17, 70)
        else:
            x, y = PLACES["gate"]
            age = rng.uniform(16, 40)
        lo, hi = self.s.old_age
        p = Person(id=self.next_id, name=name, color=color, traits=traits, home=home, x=x, y=y, age=round(age, 1),
                   lifespan=round(rng.uniform(lo, hi), 1), arrived=self.tick,
                   grain=rng.randint(5, 12) if founder else rng.randint(2, 6),
                   coins=rng.randint(3, 16) if founder else rng.randint(2, 10),
                   food=rng.uniform(0.6, 0.95), rest=rng.uniform(0.7, 1.0), social=rng.uniform(0.4, 0.8))
        p.llm_next = self.tick
        self.next_id += 1
        for q in self.living():
            if founder:
                p.trust[q.id] = round(rng.gauss(0.05, self.s.trust_noise), 3)
                q.trust[p.id] = round(rng.gauss(0.05, self.s.trust_noise), 3)
            else:
                p.trust[q.id] = 0.0
                q.trust[p.id] = 0.0
        self.people[p.id] = p
        return p

    def age_of(self, p: Person) -> float:
        return p.age + (self.tick - p.arrived) / 24 / self.s.year_days_age

    # ------------------------------------------------------------- map helpers
    @staticmethod
    def walkable(x, y):
        return 0 <= x < W and 0 <= y < H and MAP[y][x] not in BLOCKED

    def dist_map(self, target):
        """Steps from every tile to `target` (8 neighbours), cached."""
        d = self._dist.get(target)
        if d is not None:
            return d
        d = [[10_000] * W for _ in range(H)]
        tx, ty = target
        d[ty][tx] = 0
        q = deque([target])
        while q:
            x, y = q.popleft()
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    nx, ny = x + dx, y + dy
                    if (dx or dy) and self.walkable(nx, ny) and d[ny][nx] > d[y][x] + 1:
                        d[ny][nx] = d[y][x] + 1
                        q.append((nx, ny))
        self._dist[target] = d
        return d

    def steps(self, p: Person, target) -> int:
        return self.dist_map(tuple(target))[p.y][p.x]

    def travel(self, p: Person, target) -> int:
        return math.ceil(self.steps(p, target) / self.s.speed)

    def move(self, p: Person, target) -> bool:
        """Walk up to `speed` tiles toward target. True when there."""
        target = tuple(target)
        d = self.dist_map(target)
        for _ in range(self.s.speed):
            if (p.x, p.y) == target:
                return True
            best = None
            for dx, dy in ((0, -1), (1, 0), (0, 1), (-1, 0), (1, -1), (1, 1), (-1, 1), (-1, -1)):
                nx, ny = p.x + dx, p.y + dy
                if 0 <= nx < W and 0 <= ny < H and d[ny][nx] < d[p.y][p.x]:
                    if best is None or d[ny][nx] < d[best[1]][best[0]]:
                        best = (nx, ny)
            if best is None:
                return (p.x, p.y) == target
            p.x, p.y = best
        return (p.x, p.y) == target

    def spot(self, place: str, p: Person):
        spots = self.spots[place]
        return spots[(p.id * 7 + self.day) % len(spots)]

    @staticmethod
    def near(a: Person, b: Person, r=1) -> bool:
        return max(abs(a.x - b.x), abs(a.y - b.y)) <= r

    def outside(self, p: Person) -> bool:
        """Visible in the open: not asleep or sitting at home."""
        return p.status == "alive" and not (p.act in ("sleep", "home") and (p.x, p.y) == p.home)

    def at_place(self, p: Person, place: str, r=2) -> bool:
        px, py = PLACES[place]
        if place in ("square", "market"):
            return (p.x, p.y) in self.spots[place]
        return max(abs(p.x - px), abs(p.y - py)) <= r

    # ------------------------------------------------------------- trust
    def nudge(self, a: Person, b: Person, delta: float, reason: str | None = None):
        """a's trust in b moves by delta (bad news hits harder for hot tempers)."""
        if a.id == b.id or a.status != "alive":
            return
        old = a.trust.get(b.id, 0.0)
        if delta < 0:
            delta *= 0.6 + 0.8 * a.t("temper")
        else:
            delta *= 1.0 - max(0.0, old)            # the closer they are, the less one kindness adds
        a.trust[b.id] = max(-1.0, min(1.0, old + delta))
        if reason:
            a.reasons[b.id] = reason

    def offend(self, observer: Person, culprit: Person, reason: str, delta=-0.07):
        """A norm broken in front of someone who keeps it: once a day per observer, culprit and reason."""
        key = (culprit.id, reason)
        if observer.id == culprit.id or observer.seen.get(key) == self.day:
            return
        observer.seen[key] = self.day
        self.nudge(observer, culprit, delta * (0.5 + observer.t("conformity")), reason)
        observer.remember(self.tick, f"saw {culprit.name}: {sp.REASONS_BAD[reason].format(v='someone').lower()}")

    def mean_trust_in(self, p: Person) -> float:
        vals = [q.trust.get(p.id, 0.0) for q in self.living() if q.id != p.id]
        return sum(vals) / len(vals) if vals else 0.0

    # ------------------------------------------------------------- customs
    def holders(self, c: cu.Custom) -> list[Person]:
        return [p for p in self.living() if c.id in p.customs]

    def holds(self, p: Person, do: str) -> list[cu.Custom]:
        return [self.customs[cid] for cid in p.customs if self.customs[cid].do == do]

    def holds_active(self, p: Person, do: str) -> cu.Custom | None:
        for c in self.holds(p, do):
            if cu.window(c, self).active:
                return c
        return None

    def window_key(self, c: cu.Custom) -> int:
        return self.day

    def new_custom(self, do, when, where, amount, proposer: Person | None, parent=None, text=None, by_model=False):
        for c in self.customs.values():
            if c.alive and c.key() == (do, when, where, amount if do in cu.HAS_AMOUNT else 0):
                return c, False
        cid = len(self.customs) + 1
        words = text or cu.describe(do, when, where, amount)
        c = cu.Custom(id=cid, do=do, when=when, where=where, amount=amount, text=words,
                      proposer=proposer.id if proposer else None, parent=parent, born=self.tick, by_model=by_model)
        self.customs[cid] = c
        self.totals["proposed"] += 1
        return c, True

    def adopt(self, p: Person, c: cu.Custom, sat=0.2, source: Person | None = None):
        if c.id in p.customs or not c.alive:
            return
        p.customs[c.id] = sat
        p.heard[c.id] = self.tick
        p.remember(self.tick, f"took up '{c.text}'" + (f" from {source.name}" if source else ""))
        self.event("adopt", f"{p.name} keeps '{c.text}' now ({c.label()}, {len(self.holders(c))} keep it)",
                   echo=False, who=p.id, custom=c.id, source=source.id if source else None)

    def drop(self, p: Person, c: cu.Custom, why: str):
        if c.id not in p.customs:
            return
        del p.customs[c.id]
        p.remember(self.tick, f"gave up '{c.text}'")
        self.event("drop", f"{p.name} gives up '{c.text}' ({c.label()}): {why}", echo=False, who=p.id, custom=c.id)

    def satisfy(self, p: Person, c: cu.Custom, payoff: float):
        if c.id in p.customs:
            p.customs[c.id] = max(-1.0, min(1.0, 0.8 * p.customs[c.id] + 0.2 * payoff))

    def expected(self, p: Person, c: cu.Custom) -> float:
        """How good a custom looks to p, before trying it (-1..1)."""
        t = p.t
        grains = sorted(q.grain for q in self.living())
        median = grains[len(grains) // 2] if grains else 0
        winterish = self.season in ("autumn", "winter")
        if c.do == "share":
            return 0.12 * (median - p.grain) + 0.6 * t("generosity") - 0.25 + (0.2 if winterish else 0)
        if c.do in ("gather", "mourn"):
            return 0.7 * (1 - p.social) + 0.5 * t("sociability") - 0.35
        if c.do == "feast":
            return 0.5 * (1 - p.social) + 0.4 * t("sociability") - 0.2 - (0.3 if p.grain < 4 else 0)
        if c.do == "greet":
            return 0.4 * t("sociability") + 0.2 * t("conformity") - 0.1
        if c.do == "rest":
            return 0.6 * (1 - p.rest) + 0.6 * (1 - t("diligence")) - 0.4 - (0.3 if p.grain < 4 else 0)
        if c.do == "no_trade":
            cheated = sum(1 for r in p.reasons.values() if r == "dear")
            return 0.25 * cheated + 0.3 * t("conformity") - 0.4 * (1 - t("generosity")) - 0.05
        if c.do == "store":
            return (0.35 if winterish else 0.0) + 0.3 * (1 - min(p.grain, 20) / 20) + 0.25 * t("conformity") - 0.2
        if c.do == "welcome":
            return 0.6 * t("generosity") + 0.3 * t("sociability") - 0.4
        return 0.0

    def consider(self, p: Person, c: cu.Custom, source: Person | None) -> bool:
        """p hears about custom c (from source). Adopt it?"""
        if c.id in p.customs or not c.alive or p.status != "alive":
            return False
        last = p.heard.get(c.id)
        if last is not None and self.tick - last < 36:
            return False
        p.heard[c.id] = self.tick
        trust = p.trust.get(source.id, 0.0) if source else 0.1
        friends = [q for q in self.living() if q.id != p.id and p.trust.get(q.id, 0) > 0.2]
        frac = sum(1 for q in friends if c.id in q.customs) / len(friends) if friends else 0.0
        x = (-0.9 + 1.6 * trust + 1.4 * p.t("conformity") * frac + 1.3 * self.expected(p, c)
             + 0.5 * p.t("curiosity") - 0.25 * len(p.customs))
        if self.rng.random() < 1 / (1 + math.exp(-3.0 * x)):
            self.adopt(p, c, source=source)
            return True
        return False

    # ------------------------------------------------------------- speech and events
    def event(self, kind, msg, echo=True, **data):
        self.events.append((self.tick, kind, msg, dict(data, echo=echo)))

    def say(self, a: Person, b: Person | None, text: str, topic: str, notable=False):
        self.messages += 1
        self.totals["messages"] += 1
        rec = {"tick": self.tick, "who": a.id, "name": a.name, "to": b.id if b else None,
               "to_name": b.name if b else None, "text": text, "topic": topic}
        self.said.append(rec)
        if notable:
            self.event("say", f'{a.name}{" to " + b.name if b else ""}: "{text}"', who=a.id,
                       to=b.id if b else None, topic=topic)

    # ------------------------------------------------------------- the hour
    def step(self) -> dict:
        self.messages = 0
        self.trades = 0
        self.said = []
        if self.hour == 0:
            self.daily()
            if self.day % self.s.season_days == 0:
                self.season_start()
        self.grow()
        if self.hour == 9:
            self.maybe_newcomer()
        people = self.living()
        self.rng.shuffle(people)
        for p in people:
            if p.status == "alive":
                self.live(p)
        self.interact()
        vit = self.vitals()
        self.last = self.snapshot()        # this hour, for town.jsonl
        self.tick += 1
        return vit

    def grow(self):
        g = self.s.growth[SEASONS.index(self.season)]
        if g:
            for k, v in self.fields.items():
                if v < 1.0:
                    self.fields[k] = min(1.0, v + g)
        else:                                       # winter: what is left in the fields rots
            for k, v in self.fields.items():
                self.fields[k] = max(0.0, v - self.s.frost)

    def live(self, p: Person):
        s = self.s
        asleep = p.act == "sleep"
        p.food = max(0.0, p.food - s.hunger)
        p.rest = min(1.0, p.rest + s.sleep_gain) if asleep else max(0.0, p.rest - s.tire)
        p.social = max(0.0, p.social - s.lonely)
        if p.grain > 0 and (p.food < 0.45 and not asleep or p.food < 0.15):
            p.grain -= 1
            p.food = min(1.0, p.food + s.grain_food)
        if p.food <= 0:
            p.health -= 1 / s.starve_hours
            if not p.starving:
                p.starving = True
                self.event("hunger", f"{p.name} has run out of food ({p.grain} grain, {p.coins} coins)", who=p.id)
                p.remember(self.tick, "went hungry")
        else:
            p.health = min(1.0, p.health + 1 / (2 * s.starve_hours))
            p.starving = False
        if p.health <= 0:
            self.die(p, "hunger")
            return
        if self.needs_plan(p):
            p.plan = self.mind.decide(self, p)
        self.act(p)

    def needs_plan(self, p: Person) -> bool:
        pl = p.plan
        if pl is None or pl.get("done") or self.tick >= pl["until"]:
            return True
        k = pl["kind"]
        if p.leaving and k != "leave":
            return True
        if self.night() and k not in ("sleep", "leave", "steal", "home") and pl.get("src") != "llm":
            return True
        if p.food < 0.25 and p.grain == 0 and k not in ("buy", "granary", "beg", "steal", "custom", "sleep"):
            return True
        if k in ("work", "wander", "idle", "talk", "home") and pl.get("src") != "llm" and self.hour % 2 == 0:
            for cid in p.customs:                # a custom's hour is coming: think again
                c = self.customs[cid]
                if c.do in ("rest", "no_trade", "greet") or p.done.get(cid) == self.day:
                    continue
                w = cu.window(c, self)
                if w.active or w.starts_in <= 2:
                    return True
        return False

    # ------------------------------------------------------------- doing the plan
    def act(self, p: Person):
        pl = p.plan
        k = pl["kind"]
        s = self.s
        if k == "sleep":
            if self.move(p, p.home):
                p.act = "sleep" if (self.night() or p.rest < 0.9) else "home"
                self.discover(p)
                if not self.night() and p.rest >= 0.9:
                    pl["done"] = True
            else:
                p.act = "walk"
        elif k == "home":
            if self.move(p, p.home):
                p.act = "home"
                self.discover(p)
            else:
                p.act = "walk"
        elif k == "work":
            tgt = pl.get("target")
            if tgt is not None and self.fields.get(tuple(tgt), 0) < 1.0:
                who, when = self.harvested.get(tuple(tgt), (None, -99))
                if who is not None and who != p.id and self.tick - when <= 1:   # someone beat them to it
                    rival = self.people[who]
                    self.nudge(p, rival, -0.06, "patch")
                    if self.rng.random() < 0.3:
                        self.say(p, rival, sp.pick(self.rng, sp.PATCH, b=rival.name), "patch")
                tgt = None
            if tgt is None:
                tgt = self.ripe_near(p)
                pl["target"] = tgt
            if tgt is None or p.grain >= s.store_cap:
                pl["done"] = True
                p.act = "idle"
                return
            if self.move(p, tgt):
                self.fields[tuple(tgt)] = 0.0
                self.harvested[tuple(tgt)] = (p.id, self.tick)
                p.grain = min(s.store_cap, p.grain + s.harvest)
                p.act = "work"
                pl["target"] = None
                for q in self.watchers(p):           # working on a day they keep as a rest day
                    c = self.holds_active(q, "rest")
                    if c:
                        self.offend(q, p, "restday")
            else:
                p.act = "walk"
        elif k in ("sell", "buy"):
            if self.move(p, pl["target"]):
                p.act = k
            else:
                p.act = "walk"
        elif k in ("talk", "beg", "give", "welcome"):
            q = self.people.get(pl.get("who"))
            if q is None or not self.outside(q):
                pl["done"] = True
                p.act = "idle"
                return
            if self.near(p, q) or self.move(p, (q.x, q.y)) or self.near(p, q):
                p.act = "talk" if k in ("talk", "beg") else "give"
                if k in ("give", "welcome"):
                    self.give(p, q, pl.get("n", 1), welcome=(k == "welcome"), cid=pl.get("cid"))
                    pl["done"] = True
            else:
                p.act = "walk"
        elif k == "custom":
            c = self.customs.get(pl["cid"])
            if c is None or not c.alive:
                pl["done"] = True
                return
            if self.move(p, pl["target"]):
                if c.do == "store":
                    n = min(c.amount, max(0, p.grain - 3))
                    if n:
                        p.grain -= n
                        self.granary += n
                        p.given += n
                        self.satisfy(p, c, -0.05 * n + 0.25 * p.t("conformity") + (0.2 if self.season == "autumn" else 0))
                    p.done[c.id] = self.day
                    p.act = "store"
                    pl["done"] = True
                else:
                    p.act = {"share": "share", "feast": "feast", "mourn": "mourn"}.get(c.do, "gather")
                    if not cu.window(c, self).active and pl.get("arrived"):
                        pl["done"] = True
                    pl["arrived"] = True
            else:
                p.act = "walk"
        elif k == "granary":
            if self.move(p, pl["target"]):
                if self.granary > 0:
                    n = min(2, self.granary)
                    self.granary -= n
                    p.grain += n
                    p.received += n
                    p.act = "take"
                    store = self.holds(p, "store")
                    for c in store:
                        self.satisfy(p, c, 0.8)
                    if not store:                    # taking from a store you never fill
                        for q in self.watchers(p, r=6):
                            if self.holds(q, "store"):
                                self.offend(q, p, "freeride")
                    p.remember(self.tick, f"took {n} grain from the granary")
                pl["done"] = True
            else:
                p.act = "walk"
        elif k == "steal":
            v = self.people.get(pl.get("who"))
            if v is None or v.status != "alive" or v.grain <= 0:
                pl["done"] = True
                return
            if self.move(p, v.home):
                if (v.x, v.y) != v.home:
                    n = min(3, v.grain)
                    v.grain -= n
                    p.grain += n
                    p.act = "steal"
                    self.totals["thefts"] += 1
                    v.stolen_from.append((p.id, n, self.tick))
                    witnesses = [q for q in self.watchers(p, r=5) if q.id != v.id]
                    self.event("theft", f"{p.name} takes {n} grain from {v.name}'s house"
                               + (f", seen by {', '.join(q.name for q in witnesses)}" if witnesses else ", unseen"),
                               who=p.id, victim=v.id, amount=n, witnesses=[q.id for q in witnesses])
                    for q in witnesses:
                        self.nudge(q, p, -0.35, "stole")
                        q.remember(self.tick, f"saw {p.name} steal from {v.name}")
                        q.reasons[p.id] = "stole"
                    p.remember(self.tick, f"took grain from {v.name}'s house")
                pl["done"] = True
            else:
                p.act = "walk"
        elif k == "leave":
            if self.move(p, PLACES["gate"]):
                self.depart(p)
            else:
                p.act = "leave"
        else:                                         # wander, idle
            if pl.get("target") is None or self.move(p, pl["target"]):
                p.act = "idle"
            else:
                p.act = "walk"

    def ripe_near(self, p: Person):
        # patches a friend is heading for are left to them; anyone else's are fair game
        taken = {tuple(q.plan["target"]) for q in self.living()
                 if q.id != p.id and q.plan and q.plan["kind"] == "work" and q.plan.get("target")
                 and p.trust.get(q.id, 0.0) > 0.15}
        best, bd = None, 10_000
        for (x, y), v in self.fields.items():
            if v >= 1.0 and (x, y) not in taken:
                d = max(abs(x - p.x), abs(y - p.y))
                if d < bd:
                    best, bd = (x, y), d
        return best

    def ripe_count(self) -> int:
        return sum(1 for v in self.fields.values() if v >= 1.0)

    def watchers(self, p: Person, r=6) -> list[Person]:
        return [q for q in self.living() if q.id != p.id and self.outside(q) and self.near(p, q, r)]

    def give(self, a: Person, b: Person, n: int, welcome=False, cid=None):
        n = max(0, min(n, a.grain - 1 if a.grain > 1 else 0))
        if n <= 0 or b.status != "alive":
            return
        a.grain -= n
        b.grain += n
        a.given += n
        b.received += n
        self.nudge(b, a, 0.18 + 0.05 * n, "gave" if not welcome else "welcomed")
        self.nudge(a, b, 0.04)
        b.remember(self.tick, f"{a.name} gave me {n} grain")
        if welcome:
            self.say(a, b, sp.pick(self.rng, sp.WELCOME, b=b.name), "welcome", notable=True)
            a.done[("welcomed", b.id)] = True
            c = self.customs.get(cid)
            if c:
                a.done[c.id] = self.day
                self.satisfy(a, c, 0.3 + 0.3 * a.t("generosity") - 0.08 * n)
        else:
            self.say(a, b, sp.pick(self.rng, sp.GIVE, b=b.name), "give")
            self.say(b, a, sp.pick(self.rng, sp.THANKS, b=a.name), "thanks")

    def discover(self, p: Person):
        """Back home, p notices grain is missing and blames someone (not always the right person)."""
        if not p.stolen_from:
            return
        for thief_id, n, t in p.stolen_from:
            thief = self.people[thief_id]
            others = [q for q in self.living() if q.id != p.id]
            if not others:
                continue
            seen = any(q.reasons.get(thief_id) == "stole" for q in others if p.trust.get(q.id, 0) > -0.2)
            if seen or self.rng.random() < 0.5:
                blamed = thief if thief.status == "alive" else None
            else:
                blamed = min(others, key=lambda q: p.trust.get(q.id, 0.0))
            if blamed is None:
                continue
            wrong = blamed.id != thief_id
            self.nudge(p, blamed, -0.45, "stole")
            p.reasons[blamed.id] = "stole"
            p.remember(self.tick, f"{n} grain went missing; blamed {blamed.name}")
            self.event("blame", f"{p.name} finds {n} grain missing and blames {blamed.name}"
                       + (" (wrongly: it was " + thief.name + ")" if wrong else ""),
                       who=p.id, blamed=blamed.id, thief=thief_id, wrong=wrong)
            if wrong:
                self.nudge(blamed, p, -0.3, "accused")
        p.stolen_from = []

    # ------------------------------------------------------------- meeting each other
    def interact(self):
        rng = self.rng
        out = [p for p in self.living() if self.outside(p)]
        rng.shuffle(out)
        spoke = set()
        # visits: someone walked over to talk or ask
        for p in out:
            pl = p.plan or {}
            if p.act == "talk" and pl.get("kind") in ("talk", "beg") and p.id not in spoke:
                q = self.people.get(pl.get("who"))
                if q and self.outside(q) and self.near(p, q):
                    self.converse(p, q, ask=pl["kind"] == "beg")
                    spoke.update((p.id, q.id))
                    pl["done"] = True
        # customs being kept right now, at their places
        for c in [c for c in self.customs.values() if c.alive and c.do in ("share", "gather", "feast", "mourn")]:
            here = [p for p in out if p.plan and p.plan.get("kind") == "custom" and p.plan.get("cid") == c.id
                    and (p.x, p.y) == tuple(p.plan["target"])]
            if not here or not cu.window(c, self).active:
                continue
            self.keep(c, here, spoke)
        # the market
        self.market(out)
        # chance meetings
        for p in out:
            if p.id in spoke or p.act in ("sleep", "home"):
                continue
            near = [q for q in out if q.id != p.id and q.id not in spoke and self.near(p, q)]
            if not near:
                continue
            q = rng.choice(near)
            greet = self.holds(p, "greet")
            if rng.random() < (0.5 if greet else 0.1 + 0.15 * p.t("sociability")):
                if (min(p.id, q.id), max(p.id, q.id)) in self.feuds:
                    self.say(p, q, sp.pick(rng, sp.FEUD, b=q.name), "feud")
                    self.nudge(q, p, -0.02)
                else:
                    self.converse(p, q, short=True)
                    for c in greet:
                        self.satisfy(p, c, 0.2 + 0.3 * p.t("sociability"))
                spoke.update((p.id, q.id))
        # proposals: someone with an audience may put forward a new custom
        if out:
            p = rng.choice(out)
            audience = [q for q in out if q.id != p.id and self.near(p, q, 3)]
            if len(audience) >= 2 and not self.night():
                self.mind.maybe_propose(self, p, audience)

    def converse(self, a: Person, b: Person, ask=False, short=False):
        rng = self.rng
        a.social = min(1.0, a.social + 0.18)
        b.social = min(1.0, b.social + 0.18)
        shared = len(set(a.customs) & set(b.customs))
        differ = len(set(a.customs) ^ set(b.customs))
        self.nudge(a, b, 0.006 + 0.012 * shared - 0.004 * differ)
        self.nudge(b, a, 0.006 + 0.012 * shared - 0.004 * differ)
        feud = (min(a.id, b.id), max(a.id, b.id)) in self.feuds
        if feud:
            self.say(a, b, sp.pick(rng, sp.FEUD, b=b.name), "feud")
            self.nudge(b, a, -0.03)
            return
        if ask or (a.grain == 0 and a.food < 0.4 and b.grain > 5):
            self.say(a, b, sp.pick(rng, sp.HUNGRY, b=b.name), "hungry")
            if b.grain > 3 and rng.random() < b.t("generosity") * (0.6 + b.trust.get(a.id, 0.0)):
                self.give(b, a, 1 + (b.grain > 10))
            else:
                self.say(b, a, sp.pick(rng, sp.REFUSE, b=a.name), "refuse")
                self.nudge(a, b, -0.08, "refused")
            return
        if short:
            when = "morning" if self.hour < 11 else "day" if self.hour < 18 else "evening"
            self.say(a, b, sp.pick(rng, sp.GREET[when], b=b.name), "greet")
            return
        r = rng.random()
        pitch = [self.customs[cid] for cid in a.customs if cid not in b.customs and self.customs[cid].alive]
        if pitch and r < 0.45:
            c = rng.choice(pitch)
            prop = self.people.get(c.proposer)
            line = sp.pick(rng, sp.PITCH, c=c.text, b=b.name,
                           p=prop.name if prop and prop.id not in (a.id, b.id) else "Everyone")
            self.say(a, b, line, "pitch")
            took = self.consider(b, c, a)
            self.say(b, a, sp.pick(rng, sp.AGREE if took else sp.DISAGREE), "reply")
            return
        opinions = [(cid, v) for cid, v in a.trust.items()
                    if abs(v) > 0.3 and cid != b.id and self.people[cid].status == "alive"]
        if opinions and r < 0.8:
            cid, v = max(opinions, key=lambda o: abs(o[1]))
            c_ = self.people[cid]
            if v < 0:
                reason = a.reasons.get(cid, "feud")
                why = sp.REASONS_BAD.get(reason, "").format(v=self.victim_of(c_, a))
                self.say(a, b, sp.pick(rng, sp.GOSSIP_BAD, x=c_.name, r=why).strip(), "gossip")
            else:
                self.say(a, b, sp.pick(rng, sp.GOSSIP_GOOD, x=c_.name), "gossip")
            # b's view of c moves toward a's, as far as b trusts a
            w = 0.25 * max(0.0, b.trust.get(a.id, 0.0) + 0.25)
            old = b.trust.get(cid, 0.0)
            self.nudge(b, c_, w * (v - old), a.reasons.get(cid) if v < 0 else None)
            return
        self.say(a, b, sp.pick(rng, sp.SEASON[self.season]), "chat")

    def victim_of(self, thief: Person, teller: Person) -> str:
        return "me" if teller.reasons.get(thief.id) == "stole" else "a neighbour"

    def keep(self, c: cu.Custom, here: list[Person], spoke: set):
        """The people at a custom's place, during its hours, do what it says."""
        rng = self.rng
        n = len(here)
        if n > self.records["gathering"]:
            self.records["gathering"] = n
            if self.day >= 2:
                self.event("record", f"{n} people at the {c.where} at once, the most yet ('{c.text}')",
                           custom=c.id, n=n)
        holders = [p for p in here if c.id in p.customs]
        fresh = [p for p in here if p.done.get(c.id) != self.day]
        if n >= 2:                               # passers-by see it being kept
            for q in self.living():
                if q.id not in [p.id for p in here] and self.outside(q) and c.id not in q.customs \
                        and any(self.near(q, p, 4) for p in here) and rng.random() < 0.25:
                    self.consider(q, c, rng.choice(here))
        if c.do == "share":
            givers = sorted((p for p in here if p.grain >= c.amount + 6), key=lambda p: -p.grain)
            takers = sorted((p for p in here if p.grain <= 2), key=lambda p: p.grain)
            for g in givers:
                if g.done.get(c.id) == self.day or not takers:
                    continue
                t = takers.pop(0)
                if t.id == g.id:
                    continue
                self.say(g, t, sp.pick(rng, sp.SHARE), "share")
                self.give(g, t, c.amount)
                g.done[c.id] = self.day
                self.satisfy(g, c, -0.12 * c.amount + 0.5 * g.t("generosity") + 0.1)
                self.satisfy(t, c, 0.7)
                if c.id not in t.customs:            # taking without keeping it
                    for h in holders:
                        if h.id != t.id:
                            self.offend(h, t, "freeride", delta=-0.04)
            for p in fresh:
                if p.done.get(c.id) != self.day and p.grain > 2:
                    self.satisfy(p, c, 0.15 * p.t("conformity") - 0.05)
        else:
            social = 0.08 if c.do != "feast" else 0.1
            for p in here:
                p.social = min(1.0, p.social + social)
            for p in fresh:
                if c.do == "feast" and p.grain > 0:
                    p.grain -= 1
                    p.food = min(1.0, p.food + self.s.grain_food)
                bond = 0.04 if c.do != "gather" else 0.03
                for q in here:
                    if q.id != p.id:
                        self.nudge(p, q, bond)
                p.done[c.id] = self.day
                pay = (0.3 * (n - 1) / max(1, len(self.living()) - 1) + 0.3 * p.t("conformity")
                       + 0.3 * p.t("sociability") - 0.2 * p.t("diligence"))
                if c.do == "feast":
                    pay += 0.2 - (0.4 if p.grain < 3 else 0)
                self.satisfy(p, c, pay)
            if n >= 2:
                for p in here:
                    if p.id in spoke or rng.random() > 0.35:
                        continue
                    q = rng.choice([q for q in here if q.id != p.id])
                    if c.do == "mourn" and self.graves:
                        dead = self.people[self.graves[-1][0]]
                        self.say(p, q, sp.pick(rng, sp.MOURN, d=dead.name), "mourn")
                    elif c.do == "feast" and rng.random() < 0.4:
                        self.say(p, None, sp.pick(rng, sp.FEAST), "feast")
                    else:
                        self.converse(p, q)
                    spoke.update((p.id, q.id))

    def market(self, out):
        sellers = [p for p in out if p.act == "sell" and (p.x, p.y) in self.spots["market"] and p.grain > 3]
        buyers = [p for p in out if p.act == "buy" and (p.x, p.y) in self.spots["market"]]
        if not sellers or not buyers:
            return
        rng = self.rng
        buyers.sort(key=lambda p: p.food)
        rng.shuffle(sellers)
        winter = 1.3 if self.season == "winter" else 1.0
        for b in buyers:
            if not sellers:
                break
            s_ = max(sellers, key=lambda s: b.trust.get(s.id, 0.0))
            ask = max(1, round(self.price * winter * (0.8 + 0.8 * (1 - s_.t("generosity")))))
            n = min(3, s_.grain - 3, b.coins // ask)
            if n <= 0:
                continue
            if ask > 1.6 * self.price and b.food > 0.3:
                self.say(b, s_, sp.pick(rng, sp.TOO_DEAR, b=s_.name, p=ask), "trade")
                self.nudge(b, s_, -0.05, "dear")
                continue
            self.say(s_, b, sp.pick(rng, sp.SELL, n=n, p=ask), "trade")
            s_.grain -= n
            b.grain += n
            b.coins -= n * ask
            s_.coins += n * ask
            self.price = 0.85 * self.price + 0.15 * ask / winter
            self.trades += 1
            self.totals["trades"] += 1
            self.nudge(b, s_, 0.04 if ask <= 1.25 * self.price else -0.06, None if ask <= 1.25 * self.price else "dear")
            self.nudge(s_, b, 0.03)
            b.plan["done"] = True
            if s_.grain <= 3:
                s_.plan["done"] = True
                sellers.remove(s_)
            for q in out:                              # trading while they keep a no-trade custom
                if q.id in (b.id, s_.id) or not self.near(q, b, 6):
                    continue
                if self.holds_active(q, "no_trade"):
                    self.offend(q, s_, "notrade")
                    self.offend(q, b, "notrade")

    # ------------------------------------------------------------- the day
    def daily(self):
        rng = self.rng
        living = self.living()
        # customs: dropped when they don't pay, or when nobody else keeps them
        for p in living:
            for cid, sat in list(p.customs.items()):
                c = self.customs[cid]
                if sat < -0.12 and rng.random() < 0.5:
                    self.drop(p, c, "it doesn't pay")
                elif len(self.holders(c)) == 1 and self.tick - c.born > 72 and rng.random() < 0.2:
                    self.drop(p, c, "nobody else keeps it")
        for p in living:                       # opinions fade a little each day
            for k in p.trust:
                p.trust[k] *= 0.99
        pop = len(living)
        for c in self.customs.values():
            if not c.alive:
                continue
            n = len(self.holders(c))
            c.peak = max(c.peak, n)
            if n == 0:
                c.died = self.tick
                days = (c.died - c.born) // 24
                self.event("abandon", f"nobody keeps '{c.text}' any more ({c.label()}, lived "
                           f"{days} day{'' if days == 1 else 's'}, at most {c.peak} kept it)", custom=c.id)
                continue
            if pop >= 4 and n > pop / 2 and not c.majority:
                c.majority = True
                c.ever_majority = True
                self.event("majority", f"most of the town keeps '{c.text}' now: {n} of {pop} ({c.label()})",
                           custom=c.id, n=n, population=pop)
            elif c.majority and n < 0.4 * pop:
                c.majority = False
                self.event("fade", f"'{c.text}' has lost its hold: {n} of {pop} still keep it ({c.label()})",
                           custom=c.id, n=n, population=pop)
            days = (self.tick - c.born) // 24
            if days > self.records["custom_days"] and days in (16, 32, 64, 128, 256, 512):
                self.records["custom_days"] = days
                self.event("record", f"'{c.text}' has lasted {days} days, the longest yet ({c.label()})",
                           custom=c.id, days=days)
        # feuds start and end
        for a in living:
            for b in living:
                if a.id >= b.id:
                    continue
                key = (a.id, b.id)
                ta, tb = a.trust.get(b.id, 0.0), b.trust.get(a.id, 0.0)
                if key not in self.feuds and ta < -0.45 and tb < -0.45:
                    self.feuds[key] = self.tick
                    self.totals["feuds"] += 1
                    why = a.reasons.get(b.id) or b.reasons.get(a.id) or "feud"
                    self.event("feud", f"{a.name} and {b.name} are feuding (trust {ta:+.2f} and {tb:+.2f}; "
                               f"{sp.REASONS_BAD.get(why, '').format(v='someone').rstrip('.').lower()})",
                               a=a.id, b=b.id)
                elif key in self.feuds:
                    common = [self.customs[c] for c in set(a.customs) & set(b.customs)]
                    calm = 1 - (a.t("temper") + b.t("temper")) / 2
                    why = ""
                    if ta > -0.15 and tb > -0.15:
                        why = "time heals"
                    elif self.tick - self.feuds[key] > 24 * 4 and rng.random() < 0.03 * calm + 0.04 * len(common):
                        why = f"they keep '{common[0].text}' together" if common else "they talk it out"
                    if why:
                        del self.feuds[key]
                        a.trust[b.id] = max(ta, -0.05)
                        b.trust[a.id] = max(tb, -0.05)
                        self.event("peace", f"{a.name} and {b.name} make peace: {why}", a=a.id, b=b.id)
        # circles of friends
        self.update_circles(living)
        # leaving, old age
        for p in living:
            if p.status != "alive":
                continue
            mt = self.mean_trust_in(p)
            if not p.leaving and self.tick - p.arrived > 24 * 6 and mt < -0.3 and rng.random() < 0.3:
                p.leaving = True
                p.cause = f"nobody here trusts {p.name} (mean trust {mt:+.2f})"
            elif not p.leaving and p.grain == 0 and p.food < 0.5 and self.ripe_count() < 3 \
                    and rng.random() < 0.08 + 0.3 * (1 - p.t("conformity")) * max(0.0, -mt + 0.3):
                p.leaving = True
                p.cause = "to find food elsewhere"
            if self.age_of(p) >= p.lifespan:
                self.die(p, "old age")
        # records
        if pop > self.records["population"]:
            self.records["population"] = pop
            self.event("record", f"{pop} people live here, the most yet", n=pop)
        if self.granary >= self.records["granary"] + 10:
            self.records["granary"] = self.granary
            self.event("record", f"the granary holds {self.granary} grain, the most yet", n=self.granary)
        if living:
            rich = max(living, key=lambda p: p.coins + p.grain * self.price)
            w = rich.coins + rich.grain * self.price
            if w > 1.3 * max(self.records["wealth"], 30):
                self.records["wealth"] = w
                self.event("record", f"{rich.name} is the richest anyone has been: {rich.coins} coins and "
                           f"{rich.grain} grain", who=rich.id)

    def update_circles(self, living):
        parent = {p.id: p.id for p in living}

        def root_of(i):
            trail = []
            while parent[i] != i:
                trail.append(i)
                i = parent[i]
            for j in trail:
                parent[j] = i
            return i
        for a in living:
            for b in living:
                if a.id < b.id and min(a.trust.get(b.id, 0), b.trust.get(a.id, 0)) > 0.35:
                    parent[root_of(a.id)] = root_of(b.id)
        groups = {}
        for p in living:
            groups.setdefault(root_of(p.id), []).append(p.id)
        circles = sorted((sorted(g) for g in groups.values() if len(g) >= 2), key=lambda g: (-len(g), g))
        def shape(cs):
            return [len(g) for g in cs]
        if shape(circles) != shape(self.circles) and (len(circles) >= 2 or (circles and len(circles[0]) >= 3)):
            names = " | ".join(", ".join(self.people[i].name for i in g) for g in circles)
            self.event("circles", f"circles of friends now: {names}", circles=circles)
        self.circles = circles

    def season_start(self):
        living = self.living()
        alive = [c for c in self.customs.values() if c.alive]
        top = max(alive, key=lambda c: len(self.holders(c)), default=None)
        stock = sum(p.grain for p in living) + self.granary
        msg = (f"{self.season} of year {self.year}: {len(living)} {'person' if len(living) == 1 else 'people'}, "
               f"{len(alive)} custom{'' if len(alive) == 1 else 's'}")
        if top:
            msg += f", most kept: '{top.text}' ({len(self.holders(top))} of {len(living)})"
        msg += f", {stock} grain in store, mean trust {self.mean_trust():+.2f}"
        self.event("season", msg, season=self.season, year=self.year)

    def maybe_newcomer(self):
        s = self.s
        pop = len(self.living())
        if pop >= s.max_people or self.season == "winter":
            return
        stock = (sum(q.grain for q in self.living()) + self.granary) / max(1, pop)
        rate = s.newcomers * (2.0 if pop < 6 else 1.0) * max(0.0, min(1.5, (stock - 5) / 8))
        if self.rng.random() >= rate:
            return
        p = self.add_person()
        if p is None:
            return
        self.last_arrival = self.tick
        self.totals["arrivals"] += 1
        p.plan = {"kind": "home", "until": self.tick + 8, "src": "free"}
        brought = ""
        if self.rng.random() < 0.5:
            do = self.rng.choice(["gather", "feast", "share", "greet", "rest", "store", "welcome"])
            whens, wheres = cu.FITS[do]
            c, new = self.new_custom(do, self.rng.choice(whens), self.rng.choice(wheres),
                                     self.rng.randint(1, 2), None)
            self.adopt(p, c, sat=0.4)
            brought = f", bringing a custom from home: '{c.text}' ({c.label()})"
        self.event("arrive", f"{p.name} ({p.describe()}) walks in on the east road with {p.grain} grain"
                   f"{brought}", who=p.id)
        self.say(p, None, sp.pick(self.rng, sp.ARRIVE, a=p.name), "arrive")

    def die(self, p: Person, cause: str):
        p.status = "dead"
        p.ended = self.tick
        p.cause = cause
        p.act = "dead"
        self.last_death = self.tick
        self.totals["deaths"] += 1
        self.graves.append([p.id, self.tick])
        heirs = [q for q in self.living() if q.id != p.id]
        heir = max(heirs, key=lambda q: p.trust.get(q.id, 0.0)) if heirs else None
        will = ""
        if heir and (p.grain or p.coins):
            heir.grain += p.grain
            heir.coins += p.coins
            will = f"; {heir.name} inherits {p.grain} grain and {p.coins} coins"
        for q in heirs:
            q.remember(self.tick, f"{p.name} died")
        self.feuds = {k: v for k, v in self.feuds.items() if p.id not in k}
        days = (self.tick - p.arrived) // 24
        self.event("death", f"{p.name} dies of {cause} at {self.age_of(p):.0f}, after "
                   f"{days} day{'' if days == 1 else 's'} in town{will}", who=p.id, cause=cause)
        p.grain = p.coins = 0
        p.plan = None

    def depart(self, p: Person):
        p.status = "left"
        p.ended = self.tick
        p.act = "gone"
        self.totals["left"] += 1
        self.feuds = {k: v for k, v in self.feuds.items() if p.id not in k}
        self.event("leave", f"{p.name} leaves town on the east road: {p.cause}", who=p.id)
        p.plan = None

    # ------------------------------------------------------------- numbers
    def mean_trust(self) -> float:
        living = self.living()
        vals = [a.trust.get(b.id, 0.0) for a in living for b in living if a.id != b.id]
        return sum(vals) / len(vals) if vals else 0.0

    def vitals(self) -> dict:
        living = self.living()
        pop = len(living)
        alive = [c for c in self.customs.values() if c.alive]
        top = max((len(self.holders(c)) for c in alive), default=0)
        wealth = [p.coins + p.grain * self.price for p in living]
        return {
            "day": self.day,
            "hour": self.hour,
            "population": pop,
            "customs": len(alive),
            "top_custom_share": round(top / pop, 4) if pop else 0.0,
            "mean_trust": round(self.mean_trust(), 4),
            "wealth_gini": round(gini(wealth), 4),
            "messages": self.messages,
            "food_stock": sum(p.grain for p in living) + self.granary,
            "granary": self.granary,
            "hungry": sum(1 for p in living if p.food < 0.2),
            "feuds": len(self.feuds),
            "circles": len(self.circles),
            "trades": self.trades,
            "price": round(self.price, 3),
            "ripe_fields": self.ripe_count(),
            "llm_calls": getattr(getattr(self.mind, "llm", None), "calls", 0),
            "arrivals": self.totals["arrivals"],
            "deaths": self.totals["deaths"],
            "left": self.totals["left"],
            **(self.mind.extra_vitals(self) if hasattr(self.mind, "extra_vitals") else {}),
        }

    def snapshot(self) -> dict:
        """What render.py needs to draw this hour."""
        people = []
        for p in self.living():
            people.append([p.id, p.x, p.y, ACTS.index(p.act) if p.act in ACTS else 0, p.grain, p.coins,
                           round(p.food, 2), sorted(p.customs)])
        edges = []
        living = self.living()
        for a in living:
            for b in living:
                if a.id < b.id:
                    w = min(a.trust.get(b.id, 0.0), b.trust.get(a.id, 0.0))
                    if w > 0.35 or (a.id, b.id) in self.feuds:
                        edges.append([a.id, b.id, round(w, 2)])
        crop = "".join(str(min(9, int(v * 9.999))) for v in self.fields.values())
        customs = [[c.id, len(self.holders(c))] for c in self.customs.values() if c.alive]
        return {"t": self.tick, "h": self.hour, "d": self.day, "s": self.season, "p": people,
                "f": crop, "g": self.granary, "c": customs, "e": edges}

    def people_table(self) -> list[dict]:
        rows = []
        for p in self.people.values():
            rows.append({"id": p.id, "name": p.name, "color": p.color, "home": list(p.home),
                         "traits": p.traits, "describe": p.describe(), "arrived": p.arrived,
                         "status": p.status, "ended": p.ended, "cause": p.cause,
                         "age": round(self.age_of(p), 1) if p.status == "alive" else None,
                         "grain": p.grain, "coins": p.coins, "customs": sorted(p.customs),
                         "proposed": p.proposed, "given": p.given, "received": p.received})
        return rows

    def customs_table(self) -> list[dict]:
        rows = []
        for c in self.customs.values():
            prop = self.people.get(c.proposer)
            rows.append({"id": c.id, "text": c.text, "do": c.do, "when": c.when, "where": c.where,
                         "amount": c.amount, "proposer": prop.name if prop else "from outside",
                         "parent": c.parent, "born": c.born, "died": c.died, "peak": c.peak,
                         "holders": len(self.holders(c)) if c.alive else 0,
                         "ever_majority": c.ever_majority, "by_model": c.by_model})
        return rows

    def map_info(self) -> dict:
        return {"w": W, "h": H, "rows": MAP, "places": PLACES, "homes": self.homes,
                "fields": [list(k) for k in self.fields], "start_hour": self.s.start_hour,
                "season_days": self.s.season_days}
