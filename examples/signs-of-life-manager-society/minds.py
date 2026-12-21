"""
minds.py: how people decide what to do next.

FreeMind   no model, no network. Each option gets a score from the person's needs, traits,
           customs and the time of day; one is picked at random in proportion to exp(score / 0.25),
           using the town's seeded random generator, so the same seed gives the same life.
           It also decides when someone stands up and proposes a new custom, and which one.
LLMMind    every `every` hours (per person, staggered) a language model chooses the plan and the
           words instead (llm.py, any provider). Between those turns, and whenever a call fails or
           the cap is reached, the free logic decides. The model's choice is checked against the
           same rules: it can only pick actions the town knows how to carry out.

A plan is a dict: {"kind": ..., "until": tick, "target": (x, y), "who": person id, "cid": custom id,
"n": amount, "src": "free" or "llm"}. town.act() carries it out.
"""
from __future__ import annotations

import math
import re

import customs as cu
import speech as sp

TEMPERATURE = 0.25


class FreeMind:
    # ------------------------------------------------------------- what to do next
    def decide(self, town, p) -> dict:
        s, h, rng = town.s, town.hour, town.rng
        t = town.tick
        if p.leaving:
            return {"kind": "leave", "until": t + 24, "src": "free"}
        if town.night():
            return {"kind": "sleep", "until": town.until_hour(s.wake), "src": "free"}
        opts = []
        # customs whose hour has come (or is about to)
        for cid, sat in p.customs.items():
            c = town.customs[cid]
            if not c.alive or c.do in ("rest", "no_trade", "greet") or p.done.get(cid) == town.day:
                continue
            w = cu.window(c, town)
            if c.do == "welcome":
                new = [q for q in town.living() if q.id != p.id and t - q.arrived < 24 and q.arrived > 0
                       and town.outside(q) and not p.done.get(("welcomed", q.id))]
                if new and p.grain >= c.amount + 3:
                    opts.append((1.0 + 0.6 * p.t("generosity") + 0.5 * sat,
                                 {"kind": "welcome", "who": new[0].id, "n": c.amount, "cid": c.id,
                                  "until": t + 6}))
                continue
            if c.where == "home":
                continue
            spot = town.spot(c.where, p)
            if w.active or w.starts_in <= town.travel(p, spot) + 1:
                if c.do == "store" and p.grain < c.amount + 4:
                    continue
                if c.do == "feast" and p.grain < 1:
                    continue
                u = 1.0 + 0.8 * p.t("conformity") + 0.6 * sat
                opts.append((u, {"kind": "custom", "cid": c.id, "target": spot,
                                 "until": t + w.starts_in + 3}))
        hungry = p.grain == 0 and p.food < 0.4
        # a hungry person goes where grain is being shared, even without keeping the custom
        if hungry:
            for c in town.customs.values():
                if c.alive and c.do == "share" and c.id in p.heard and c.id not in p.customs:
                    w = cu.window(c, town)
                    spot = town.spot(c.where, p)
                    if w.active or w.starts_in <= town.travel(p, spot) + 1:
                        opts.append((1.2 + (1 - p.food), {"kind": "custom", "cid": c.id, "target": spot,
                                                          "until": t + w.starts_in + 3}))
        resting = town.holds_active(p, "rest")
        if s.work_from <= h < s.work_to and p.grain < s.store_cap and town.ripe_count() > 0:
            goal = s.store_cap * {"spring": 0.5, "summer": 0.6, "autumn": 0.85, "winter": 0.5}[town.season]
            want = max(0.0, min(1.0, (goal - p.grain) / goal))
            u = (0.3 + 1.4 * want) * (0.4 + p.t("diligence"))
            if resting:
                u *= 0.15
                town.satisfy(p, resting, 0.25 * (1 - p.rest) + 0.2 * (1 - p.t("diligence"))
                             - (0.3 if p.grain < 4 else 0.0))
            opts.append((u, {"kind": "work", "target": None, "until": t + 3}))
        no_trade = town.holds_active(p, "no_trade")
        market = s.work_from <= h < s.dusk
        price = max(1, round(town.price))
        if market and p.grain <= 3 and p.coins >= price and (p.food < 0.75 or town.season in ("autumn", "winter")):
            u = 0.7 + 1.5 * (1 - p.food) + 0.1 * (3 - p.grain)
            if no_trade:
                u *= 0.2
                town.satisfy(p, no_trade, -0.4)          # it costs them a meal
            opts.append((u, {"kind": "buy", "target": town.spot("market", p), "until": t + 4}))
        keep = 9 if town.season in ("autumn", "winter") else 6
        if market and p.grain > keep + 3 and any(q.grain <= 3 and q.coins >= price for q in town.living()):
            u = 0.3 + 0.07 * (p.grain - keep) * (1.3 - p.t("generosity"))
            if no_trade:
                u *= 0.2
                town.satisfy(p, no_trade, -0.15)
            opts.append((u, {"kind": "sell", "target": town.spot("market", p), "until": t + 6}))
        if hungry:
            if town.granary > 0:
                store = town.holds(p, "store")
                u = 1.6 if store else 0.9 - 0.6 * p.t("conformity")
                opts.append((u, {"kind": "granary", "target": town.spot("granary", p), "until": t + 5}))
            donors = [q for q in town.living() if q.id != p.id and q.grain > 5 and town.outside(q)
                      and p.trust.get(q.id, 0.0) > -0.15]
            if donors:
                d = max(donors, key=lambda q: p.trust.get(q.id, 0.0) + 0.02 * q.grain)
                opts.append((1.2 + (1 - p.food), {"kind": "beg", "who": d.id, "until": t + 4}))
            if p.food < 0.15 and p.coins < price and p.t("generosity") < 0.45:
                victims = [q for q in town.living() if q.id != p.id and q.grain >= 4 and (q.x, q.y) != q.home]
                if victims:
                    v = min(victims, key=lambda q: p.trust.get(q.id, 0.0) - 0.03 * q.grain)
                    u = 0.8 + 3.0 * (0.45 - p.t("generosity")) + 0.5 * p.t("temper")
                    opts.append((u, {"kind": "steal", "who": v.id, "until": t + 6}))
        if p.social < 0.85:
            others = [q for q in town.living() if q.id != p.id and town.outside(q)]
            if others:
                def appeal(q):
                    near = 1.0 / (1 + town.steps(p, (q.x, q.y)) / 6)
                    return (p.trust.get(q.id, 0.0) + 0.6) * near
                weights = [max(0.01, appeal(q)) for q in others]
                q = rng.choices(others, weights)[0]
                if (min(p.id, q.id), max(p.id, q.id)) not in town.feuds:
                    u = (1 - p.social) * (0.5 + p.t("sociability")) * 1.3
                    opts.append((u, {"kind": "talk", "who": q.id, "until": t + 3}))
        if h >= s.dusk + 2:
            opts.append((0.9 + (1 - p.rest), {"kind": "home", "until": town.until_hour(s.bedtime)}))
        if p.rest < 0.25:
            opts.append((1.5 * (0.5 - p.rest) + 0.5, {"kind": "sleep", "until": t + 4}))
        opts.append((0.3, {"kind": "wander", "target": self.stroll(town, p), "until": t + 2}))
        plan = self.pick(rng, opts)
        plan["src"] = "free"
        return plan

    @staticmethod
    def pick(rng, opts):
        m = max(u for u, _ in opts)
        weights = [math.exp((u - m) / TEMPERATURE) for u, _ in opts]
        return dict(rng.choices([o for _, o in opts], weights)[0])

    @staticmethod
    def stroll(town, p):
        rng = town.rng
        choices = [p.home, town.spot("square", p), town.spot("well", p)]
        for _ in range(4):
            x, y = p.x + rng.randint(-4, 4), p.y + rng.randint(-4, 4)
            if town.walkable(x, y):
                choices.append((x, y))
        return rng.choice(choices)

    # ------------------------------------------------------------- new customs
    def maybe_propose(self, town, p, audience) -> None:
        s, rng = town.s, town.rng
        if town.tick - p.last_propose < 24 * 4:
            return
        alive = [c for c in town.customs.values() if c.alive]
        pressure, kinds = self.pressures(town, p)
        rate = s.propose * (0.3 + p.t("curiosity")) * (1 + pressure) * (0.4 if len(alive) >= 10 else 1.0)
        if rng.random() >= rate:
            return
        do = rng.choices([k for k, _ in kinds], [w for _, w in kinds])[0]
        same = [c for c in alive if c.do == do]
        parent = None
        if same and rng.random() < 0.6:
            base = rng.choice(same)
            fields = cu.mutate(base, rng)
            if fields is None:
                return
            do, when, where, amount = fields
            parent = base.id
        else:
            whens, wheres = cu.FITS[do]
            when = whens[0] if rng.random() < 0.5 else rng.choice(whens)
            where = wheres[0] if rng.random() < 0.5 else rng.choice(wheres)
            amount = rng.choice((1, 1, 2, 3))
        self.announce(town, p, audience, do, when, where, amount, parent)

    def announce(self, town, p, audience, do, when, where, amount, parent=None, text=None, by_model=False,
                 line=None):
        c, new = town.new_custom(do, when, where, amount, p, parent=parent, text=text, by_model=by_model)
        p.last_propose = town.tick
        if new:
            p.proposed += 1
            base = town.customs.get(parent)
            how = f", a variant of '{base.text}' ({base.label()})" if base else ""
            town.event("propose", f"{p.name} proposes a custom: '{c.text}' ({c.label()}{how})",
                       who=p.id, custom=c.id, parent=parent, do=do, when=when, where=where, amount=amount,
                       by_model=by_model)
        town.say(p, None, line or sp.pick(town.rng, sp.PROPOSE, c=c.text), "propose", notable=new)
        town.adopt(p, c, sat=0.35)
        took = [q.name for q in audience if town.consider(q, c, p)]
        if new and took:
            town.event("spread", f"{', '.join(took)} take{'s' if len(took) == 1 else ''} it up at once "
                       f"({c.label()})", custom=c.id, n=len(took))

    @staticmethod
    def pressures(town, p):
        """What is bothering p, as (custom kind, weight) pairs, and how much (0..2)."""
        winter = town.season == "winter"
        autumn = town.season == "autumn"
        kinds = [("greet", 0.15), ("gather", 0.3), ("share", 0.2 * p.t("generosity")),
                 ("feast", 0.2 * p.t("sociability")), ("store", 0.2), ("rest", 0.15)]
        pressure = 0.0
        if p.food < 0.4 and p.grain < 3:
            kinds += [("share", 1.2 + winter), ("store", 0.4 + autumn)]
            pressure += 1.0
        if autumn:
            kinds += [("store", 0.6)]
        if p.social < 0.4:
            kinds += [("gather", 1.0), ("feast", 0.5)]
            pressure += 0.5
        if p.rest < 0.35 or p.t("diligence") < 0.3:
            kinds += [("rest", 0.8)]
            pressure += 0.3
        if any(r == "dear" for r in p.reasons.values()):
            kinds += [("no_trade", 0.6)]
            pressure += 0.3
        if town.tick - town.last_death < 72:
            kinds += [("mourn", 1.2)]
            pressure += 0.5
        if 0 < p.arrived and town.tick - p.arrived < 24 * 6:
            kinds += [("welcome", 1.0)]
        if town.tick - town.last_arrival < 48 and p.t("generosity") > 0.6:
            kinds += [("welcome", 0.6)]
        return min(pressure, 2.0), kinds


# ------------------------------------------------------------------ the language-model mind
SCHEMA = """{"action": "work | sell | buy | talk | rest | follow | propose | share | granary | wander",
 "target": "a person's name, or a custom number like c3, or empty",
 "say": "what you say out loud, under 15 words, or empty",
 "custom": null or {"do": "share | gather | rest | no_trade | store | welcome | feast | mourn | greet",
            "when": "dawn | dusk | restday | marketday | winter | autumn | newcomer | death | always",
            "where": "well | square | market | granary | graveyard | home | anywhere",
            "amount": 1, "text": "the custom in under 10 words"},
 "adopt": ["c5"], "drop": []}"""

ACTIONS = """Actions:
- work: harvest ripe fields (each ripe patch gives grain; nothing grows in winter)
- sell / buy: trade grain for coins at the market
- talk: walk over to a person (target) and talk
- rest: go home and rest
- follow: go and keep one of your customs now (target: its number)
- propose: put forward a new custom (fill in "custom"); people near you hear it
- share: give a grain or two to a person (target)
- granary: take grain from the town granary (only if you are hungry)
- wander: stroll around town
You may also start keeping customs you know ("adopt") or give some up ("drop")."""


def clean(text, limit=90) -> str:
    text = re.sub(r"[\x00-\x1f]", " ", str(text or ""))
    text = text.replace("\u2014", ", ").replace("\u2013", " to ").replace("!", ".")
    text = " ".join(text.split()).strip(" \"'")
    return text[:limit].rstrip() + ("..." if len(text) > limit else "")


class LLMMind(FreeMind):
    def __init__(self, llm, every: int):
        self.llm = llm
        self.every = max(1, int(every))
        self.fallbacks = 0

    def decide(self, town, p) -> dict:
        due = not town.night() and not p.leaving and town.tick >= p.llm_next
        if due and not self.llm.available(town.tick) and not getattr(self, "cap_told", False):
            self.cap_told = True
            town.event("llm", f"the cap of {self.llm.max_calls} model calls is reached; the free logic decides "
                       f"from here (raise LLM_MAX_CALLS for more)")
        if due and self.llm.available(town.tick):
            p.llm_next = town.tick + self.every
            plan = self.ask(town, p)
            if plan is not None:
                return plan
            self.fallbacks += 1
            if self.fallbacks in (1, 2, 3) or self.fallbacks % 10 == 0:
                town.event("llm", f"no usable reply for {p.name}; the free logic decides this turn "
                           f"({self.fallbacks} so far)", who=p.id, fallbacks=self.fallbacks)
        return super().decide(town, p)

    # -- the prompt --------------------------------------------------------
    def prompt(self, town, p) -> tuple[str, str]:
        s = town.s
        living = town.living()
        sys_ = (f"You are {p.name}, who lives in a small farming town of {len(living)} people. "
                f"You are {p.describe()}. You decide what you do for the next few hours, and you can say one "
                f"short line out loud. Speak like a villager: plain, brief, in character. "
                f"Customs are rules the townsfolk choose to keep; you can propose new ones. "
                f"Reply with one JSON object only.")
        day_kind = " (a rest day)" if town.is_restday(town.day) else " (market day)" if town.is_marketday(town.day) else ""
        lines = [f"It is {town.when()}{day_kind}, year {town.year}.",
                 f"You: food {p.food:.2f}, rest {p.rest:.2f}, social {p.social:.2f}, health {p.health:.2f} "
                 f"(0 is empty, 1 is full; one grain gives {s.grain_food} food, you lose about "
                 f"{24 * s.hunger:.2f} food a day). You own {p.grain} grain and {p.coins} coins; "
                 f"your house holds at most {s.store_cap} grain."]
        near = [q for q in living if q.id != p.id and town.outside(q) and town.near(p, q, 5)]
        if near:
            def who(q):
                f = " (you are feuding)" if (min(p.id, q.id), max(p.id, q.id)) in town.feuds else ""
                return f"{q.name} ({q.act}, you trust them {p.trust.get(q.id, 0.0):+.2f}){f}"
            lines.append("Near you: " + "; ".join(who(q) for q in near[:6]) + ".")
        else:
            lines.append("Nobody is near you.")
        others = sorted((q for q in living if q.id != p.id), key=lambda q: -abs(p.trust.get(q.id, 0.0)))[:5]
        if others:
            lines.append("Who you feel strongly about: " + "; ".join(
                f"{q.name} {p.trust.get(q.id, 0.0):+.2f}" for q in others) + ".")
        lines.append(f"Town: {town.ripe_count()} ripe field patches, the granary holds {town.granary} grain, "
                     f"a grain sells for about {town.price:.1f} coins.")
        keep = [town.customs[cid] for cid in p.customs]
        known = [c for c in town.customs.values() if c.alive and c.id not in p.customs and c.id in p.heard]
        if keep:
            lines.append("Customs you keep: " + "; ".join(
                f"[{c.label()}] {c.text} (kept by {len(town.holders(c))})" for c in keep) + ".")
        else:
            lines.append("You keep no customs yet.")
        if known:
            lines.append("Customs you have heard of: " + "; ".join(
                f"[{c.label()}] {c.text} (kept by {len(town.holders(c))})" for c in known[:6]) + ".")
        if p.memory:
            lines.append("You remember: " + "; ".join(f"day {t // 24}: {m}" for t, m in list(p.memory)[-6:]) + ".")
        lines.append(ACTIONS)
        return sys_, "\n".join(lines)

    # -- the reply ---------------------------------------------------------
    def ask(self, town, p):
        system, user = self.prompt(town, p)
        r = self.llm.ask_json(system, user, SCHEMA, tick=town.tick, agent=p.name)
        if not isinstance(r, dict):
            return None
        t = town.tick
        action = str(r.get("action", "")).strip().lower()
        target = str(r.get("target") or "").strip()
        say = clean(r.get("say"))
        q = town.by_name(target) if target else None
        for key, fn in (("adopt", self._adopt), ("drop", self._drop)):
            vals = r.get(key) or []
            if isinstance(vals, (str, int)):
                vals = [vals]
            for v in vals[:3]:
                fn(town, p, v)
        plan = None
        if action == "work":
            plan = {"kind": "work", "target": None, "until": t + 4}
        elif action in ("sell", "buy"):
            plan = {"kind": action, "target": town.spot("market", p), "until": t + 4}
        elif action == "talk":
            q = q or self._nearest(town, p)
            if q:
                plan = {"kind": "talk", "who": q.id, "until": t + 4}
        elif action == "rest":
            plan = {"kind": "sleep" if p.rest < 0.7 else "home", "until": t + 4}
        elif action == "follow":
            c = self._custom(town, target)
            if c and c.id in p.customs and c.where not in ("home", "anywhere"):
                w = cu.window(c, town)
                plan = {"kind": "custom", "cid": c.id, "target": town.spot(c.where, p),
                        "until": t + max(4, w.starts_in + 3)}
            elif c and c.do == "welcome":
                new = [x for x in town.living() if x.id != p.id and t - x.arrived < 48 and x.arrived > 0]
                if new:
                    plan = {"kind": "welcome", "who": new[0].id, "n": c.amount, "cid": c.id, "until": t + 6}
        elif action == "propose":
            spec = r.get("custom") or {}
            if isinstance(spec, dict):
                fields = cu.coerce(str(spec.get("do", "")).lower(), str(spec.get("when", "")).lower(),
                                   str(spec.get("where", "")).lower(), spec.get("amount", 1))
                if fields:
                    text = clean(spec.get("text"), 60) or None
                    if text:
                        text = text.rstrip(".").lower()
                    audience = [x for x in town.living() if x.id != p.id and town.outside(x) and town.near(p, x, 4)]
                    self.announce(town, p, audience, *fields, text=text, by_model=True, line=say or None)
                    say = ""
                    plan = {"kind": "wander", "target": town.spot("square", p), "until": t + 2}
        elif action == "share":
            q = q or self._nearest(town, p)
            if q and p.grain > 1:
                plan = {"kind": "give", "who": q.id, "n": 1 + (p.grain > 10), "until": t + 4}
        elif action == "granary":
            plan = {"kind": "granary", "target": town.spot("granary", p), "until": t + 5}
        elif action == "wander":
            plan = {"kind": "wander", "target": self.stroll(town, p), "until": t + 2}
        if plan is None:
            return None
        if say:
            to = q if q and town.near(p, q, 5) else self._nearest(town, p, r=5)
            town.say(p, to, say, "llm", notable=True)
        plan["src"] = "llm"
        town.event("llm_plan", f"{p.name} chooses {action}" + (f" ({target})" if target else ""), echo=False,
                   who=p.id, action=action, target=target)
        return plan

    @staticmethod
    def _custom(town, ref):
        m = re.search(r"\d+", str(ref or ""))
        return town.customs.get(int(m.group())) if m else None

    def _adopt(self, town, p, ref):
        c = self._custom(town, ref)
        if c and c.alive and c.id not in p.customs and c.id in p.heard:
            town.adopt(p, c, sat=0.3)

    def _drop(self, town, p, ref):
        c = self._custom(town, ref)
        if c and c.id in p.customs:
            town.drop(p, c, "the model chose to")

    @staticmethod
    def _nearest(town, p, r=24):
        near = [q for q in town.living() if q.id != p.id and town.outside(q) and town.near(p, q, r)]
        return min(near, key=lambda q: max(abs(q.x - p.x), abs(q.y - p.y))) if near else None
