#!/usr/bin/env python3
"""
render.py: draw a recorded town as a video. It reads the run folder; it never runs the town again.

    python render.py                              # the latest run -> runs/<run_id>/life.mp4
    python render.py runs/<run_id> -o life.gif    # a GIF instead (kept under 8 MB)
    python render.py --speed 24                   # hours of town time per second of video (default 40)
    python render.py --from-day 20 --days 10      # just part of the life
    python render.py --still 300                  # the town at hour 300, as a PNG
    python render.py --chart                      # vitals.png: population, customs, trust, inequality

What you see: the town from above. People are coloured discs with their initial; their house roof has
their colour. Paths wear into the grass where people walk. Fields turn from bare earth to green to gold
as they ripen. Nights darken the map and light the windows of whoever is home. Speech bubbles are lines
from talk.jsonl, the real conversation of the run. Thin grey lines join close friends; red dashed lines
join people who are feuding. Along the bottom: the day, the season, who lives here, the customs and how
many keep them, and a strip of the vitals over the whole run.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from lifelog import latest_run
from video import VideoWriter

# ------------------------------------------------------------------ palette (sRGB)
GRASS = (227, 234, 217)
WEAR = (214, 209, 196)
ROAD = (208, 201, 186)
WATER = (168, 202, 219)
WATER_LINE = (196, 222, 234)
BANK = (150, 186, 204)
BRIDGE = (184, 160, 128)
TREE = (146, 180, 139)
TREE_DARK = (118, 152, 115)
TREE_LIGHT = (170, 199, 161)
SHADOW = (205, 213, 195)
SOIL = (220, 207, 182)
SPROUT = (184, 207, 150)
RIPE = (228, 196, 98)
PAVING = (240, 237, 230)
PAVING_LINE = (226, 221, 211)
STONE = (168, 163, 154)
WELL_WATER = (122, 172, 200)
AWNING = (217, 128, 105)
AWNING_2 = (246, 241, 233)
COUNTER = (201, 168, 128)
BARN = (219, 183, 140)
BARN_ROOF = (166, 118, 90)
HOUSE = (249, 247, 242)
HOUSE_EDGE = (204, 197, 185)
EMPTY_ROOF = (206, 200, 190)
GRAVE = (176, 170, 160)
FENCE = (190, 183, 170)
INK = (42, 42, 46)
SOFT_INK = (110, 112, 118)
FRIEND = (140, 152, 166)
FEUD = (209, 73, 91)
NIGHT = (0.40, 0.48, 0.72)      # night multiplies the picture by this
GLOW = (255, 206, 120)
SEASON_GRASS = [(226, 236, 214), (230, 236, 205), (233, 234, 206), (228, 233, 234)]   # spring to winter
WEAR_RES = 8                    # desire-line buffer: pixels per tile
PANEL = (248, 247, 244)


def oklch_to_rgb(L, C, h_deg):
    """OKLCH to sRGB 0..255: equal-lightness colours for the people."""
    h = math.radians(h_deg)
    a, b = C * math.cos(h), C * math.sin(h)
    l_ = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3
    m_ = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3
    s_ = (L - 0.0894841775 * a - 1.2914855480 * b) ** 3
    rgb = [4.0767416621 * l_ - 3.3077115913 * m_ + 0.2309699292 * s_,
           -1.2684380046 * l_ + 2.6097574011 * m_ - 0.3413193965 * s_,
           -0.0041960863 * l_ - 0.7034186147 * m_ + 1.7076147010 * s_]
    out = []
    for c in rgb:
        c = min(1.0, max(0.0, c))
        c = 12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055
        out.append(round(c * 255))
    return tuple(out)


# 16 people colours: hues spread round the wheel, two lightness steps so neighbours differ
PEOPLE = [oklch_to_rgb(0.60 if i % 2 == 0 else 0.68, 0.15, (i * 360 / 16 + 15) % 360) for i in range(16)]
PEOPLE = [PEOPLE[(i * 5) % 16] for i in range(16)]      # interleave so the first ten are far apart


def mix(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def font(px: int, path: str | None = None):
    """The font given with --font, else Pillow's own (the same on every machine), else a system font."""
    if path:
        return ImageFont.truetype(path, px)
    try:
        return ImageFont.load_default(size=px)      # Pillow 10.1 and later
    except TypeError:
        pass
    for p in ("DejaVuSans.ttf", "Arial.ttf"):
        try:
            return ImageFont.truetype(p, px)
        except OSError:
            continue
    return ImageFont.load_default()


# ------------------------------------------------------------------ the recorded run
class Run:
    """Everything render.py needs, read from the run folder."""

    def __init__(self, path: Path):
        self.path = Path(path)
        self.meta = json.loads((self.path / "run.json").read_text())
        self.map = json.loads((self.path / "map.json").read_text())
        self.people = {p["id"]: p for p in json.loads((self.path / "people.json").read_text())}
        self.snaps = [json.loads(line) for line in open(self.path / "town.jsonl") if line.strip()]
        self.t0 = self.snaps[0]["t"]
        self.n = len(self.snaps)
        self.talk = {}
        tp = self.path / "talk.jsonl"
        if tp.exists():
            for line in open(tp):
                if line.strip():
                    r = json.loads(line)
                    self.talk.setdefault(r["tick"], []).append(r)
        self.events = [json.loads(line) for line in open(self.path / "log.jsonl") if line.strip()]
        self.customs = {}
        cp = self.path / "customs.csv"
        if cp.exists():
            with open(cp, newline="") as f:
                for r in csv.DictReader(f):
                    self.customs[int(r["id"])] = r
        with open(self.path / "vitals.csv", newline="") as f:
            rows = list(csv.reader(f))
        self.vitals = {k: np.array([float(r[i]) for r in rows[1:]]) for i, k in enumerate(rows[0])}
        self.W, self.H = self.map["w"], self.map["h"]
        self.fields = [tuple(f) for f in self.map["fields"]]
        self.homes = [tuple(h) for h in self.map["homes"]]
        self.start_hour = self.map.get("start_hour", 6)
        # desire lines: every hour's walk traced into a fine buffer, kept as a running total per day
        self._wear_days = {}
        R = WEAR_RES
        buf = np.zeros((self.H * R, self.W * R), np.float32)
        prev = {}
        pts_x, pts_y = [], []
        for i, s in enumerate(self.snaps):
            cur = {p[0]: (p[1], p[2]) for p in s["p"]}
            for pid, (x1, y1) in cur.items():
                if pid in prev and prev[pid] != (x1, y1):
                    x0, y0 = prev[pid]
                    n = int(max(abs(x1 - x0), abs(y1 - y0)) * R * 3) + 1
                    u = np.linspace(0, 1, n)
                    pts_x.append(((x0 + (x1 - x0) * u) + 0.5) * R)
                    pts_y.append(((y0 + (y1 - y0) * u) + 0.5) * R)
            prev = cur
            day = (s["t"] + self.start_hour) // 24
            nxt = self.snaps[i + 1] if i + 1 < self.n else None
            if nxt is None or (nxt["t"] + self.start_hour) // 24 != day:
                if pts_x:
                    xs = np.clip(np.concatenate(pts_x).astype(int), 0, self.W * R - 1)
                    ys = np.clip(np.concatenate(pts_y).astype(int), 0, self.H * R - 1)
                    np.add.at(buf, (ys, xs), 1.0)
                    pts_x, pts_y = [], []
                self._wear_days[day] = buf.copy()

    def snap(self, i):
        return self.snaps[max(0, min(self.n - 1, i))]

    def wear(self, day):
        keys = [d for d in self._wear_days if d <= day]
        return self._wear_days[max(keys)] if keys else np.zeros((self.H, self.W), np.float32)

    def color(self, pid):
        return PEOPLE[self.people[pid]["color"] % len(PEOPLE)]

    def name(self, pid):
        return self.people[pid]["name"]

    def owner(self, home, tick):
        """Who lived in a house at a given tick (or None)."""
        for p in self.people.values():
            if tuple(p["home"]) == tuple(home) and p["arrived"] <= tick and (p["ended"] is None or p["ended"] > tick):
                return p["id"]
        return None


ACTS = ["idle", "walk", "sleep", "home", "work", "sell", "buy", "talk", "gather", "share", "feast", "mourn",
        "store", "take", "steal", "give", "rest", "leave", "welcome"]
PRIORITY = {"propose": 10, "llm": 9, "arrive": 8, "welcome": 8, "mourn": 7, "feud": 7, "accuse": 7, "patch": 6,
            "hungry": 6, "share": 5, "pitch": 5, "refuse": 4, "gossip": 4, "give": 4, "feast": 4, "trade": 3,
            "thanks": 3, "reply": 2, "chat": 2, "greet": 1}


def darkness(hour: float) -> float:
    """0 at day, 1 at night, smooth at dawn (5 to 8) and dusk (18 to 22)."""
    h = hour % 24
    if 8 <= h < 18:
        return 0.0
    if h >= 22 or h < 5:
        return 1.0
    if 5 <= h < 8:
        x = (8 - h) / 3
    else:
        x = (h - 18) / 4
    return x * x * (3 - 2 * x)


# ------------------------------------------------------------------ drawing
class Painter:
    """Draws the town at any (fractional) hour as a square image of `size` pixels."""

    def __init__(self, run: Run, size: int = 720, font_path: str | None = None, bold_path: str | None = None,
                 bubbles: int = 3, bubble_seconds: float = 2.0, bubble_px: float | None = None,
                 ss: int = 2, links: bool = True):
        self.run, self.size, self.ss = run, size, ss
        self.k = size / 1080
        self.tile = size / run.W
        self.font_path, self.bold_path = font_path, bold_path or font_path
        self.max_bubbles, self.bubble_seconds = bubbles, bubble_seconds
        self.bubble_px = bubble_px or 26 * self.k
        self.links = links
        self.f_initial = font(round(self.tile * 0.52 * ss), self.bold_path)
        self.f_bubble = font(round(self.bubble_px), self.font_path)
        self.f_grave = font(round(self.tile * 0.22 * ss), self.bold_path)
        self._ground_day = None
        self._ground = None
        self._scene_key = None
        self._scene = None
        self.active = {}          # speaker id -> [text, born video time, priority, tick]
        self.last_tick = None

    # -- static and slow layers ------------------------------------------
    def ground(self, day):
        """Grass with paths worn where people have walked so far (redrawn once a town day)."""
        if self._ground_day == day:
            return self._ground
        S = self.size * self.ss
        run = self.run
        rows = run.map["rows"]
        wear = run.wear(day)
        lay = Image.fromarray(np.clip(wear / 2, 0, 255).astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(1.4))
        w_ = np.asarray(lay, np.float32)
        a = np.clip((w_ - 3.0) / 14.0, 0, 1) ** 1.5          # only paths walked again and again show
        lay = Image.fromarray((a * 255).astype(np.uint8), "L").resize((S, S), Image.BICUBIC)
        al = np.asarray(lay, np.float32)[..., None] / 255 * 0.65
        sd = run.map.get("season_days", 8)
        u = (day % (4 * sd)) / sd                     # 0..4 through the year
        s0, frac = int(u) % 4, u - int(u)
        frac = 0.0 if frac < 0.75 else (frac - 0.75) / 0.25   # each season holds, then turns in its last quarter
        g = np.array(mix(SEASON_GRASS[s0], SEASON_GRASS[(s0 + 1) % 4], frac), np.float32)
        w = np.array(WEAR, np.float32)
        img = g * (1 - al) + w * al
        self._ground = Image.fromarray(np.clip(img + 0.5, 0, 255).astype(np.uint8))
        self._ground_day = day
        self._scene_key = None
        return self._ground

    def scene(self, i):
        """The map at snapshot i: ground, river, trees, buildings, crops, roofs, graves (cached)."""
        snap = self.run.snap(i)
        day = (snap["t"] + self.run.start_hour) // 24
        key = (i, day)
        if self._scene_key == key:
            return self._scene
        img = self.ground(day).copy()
        d = ImageDraw.Draw(img)
        self.draw_map(d, snap)
        self._scene, self._scene_key = img, key
        return img

    def r(self, x, y, inset=0.0, w=1, h=1):
        T = self.tile * self.ss
        return (x * T + inset * T, y * T + inset * T, (x + w) * T - inset * T, (y + h) * T - inset * T)

    def draw_map(self, d, snap):
        run, T, ss = self.run, self.tile * self.ss, self.ss
        rows = run.map["rows"]
        k = self.k * ss
        # river and bridge
        for y, row in enumerate(rows):
            for x, ch in enumerate(row):
                if ch in "~=":
                    d.rectangle(self.r(x, y), fill=WATER)
        xs = [x for x, ch in enumerate(rows[0]) if ch == "~"]
        if xs:
            x0, x1 = min(xs) * T, (max(xs) + 1) * T
            d.line([(x0, 0), (x0, run.H * T)], fill=BANK, width=max(1, round(2 * k)))
            d.line([(x1, 0), (x1, run.H * T)], fill=BANK, width=max(1, round(2 * k)))
            for j in range(26):                                   # still water lines
                yy = (j * 0.93 + 0.3) * T
                xx = x0 + ((j * 37) % 100) / 100 * (x1 - x0 - 0.6 * T) + 0.1 * T
                d.line([(xx, yy), (xx + 0.45 * T, yy)], fill=WATER_LINE, width=max(1, round(2 * k)))
        for y, row in enumerate(rows):
            for x, ch in enumerate(row):
                if ch == "=":
                    box = self.r(x, y, 0.0)
                    d.rectangle((box[0], box[1] + 0.12 * T, box[2], box[3] - 0.12 * T), fill=BRIDGE)
                    for j in range(4):
                        xx = box[0] + (j + 0.5) * T / 4
                        d.line([(xx, box[1] + 0.14 * T), (xx, box[3] - 0.14 * T)], fill=mix(BRIDGE, INK, 0.18),
                               width=max(1, round(1.5 * k)))
        # the road in from the east
        road = [(x, y) for y, row in enumerate(rows) for x, ch in enumerate(row) if ch in ",="]
        for y in sorted({y for _, y in road}):
            xs_ = [x for x, yy in road if yy == y]
            d.rounded_rectangle((min(xs_) * T - 0.3 * T, y * T + 0.2 * T, (max(xs_) + 1) * T + 0.3 * T, y * T + 0.8 * T),
                                radius=0.3 * T, fill=ROAD)
        # square, market, granary, graveyard
        sq = [(x, y) for y, row in enumerate(rows) for x, ch in enumerate(row) if ch == "S"]
        if sq:
            x0, y0 = min(x for x, _ in sq), min(y for _, y in sq)
            x1, y1 = max(x for x, _ in sq) + 1, max(y for _, y in sq) + 1
            d.rounded_rectangle((x0 * T + 0.08 * T, y0 * T + 0.08 * T, x1 * T - 0.08 * T, y1 * T - 0.08 * T),
                                radius=0.35 * T, fill=PAVING, outline=PAVING_LINE, width=max(1, round(2 * k)))
            for gx in range(x0 + 1, x1):
                d.line([(gx * T, y0 * T + 0.3 * T), (gx * T, y1 * T - 0.3 * T)], fill=PAVING_LINE, width=max(1, round(k)))
            for gy in range(y0 + 1, y1):
                d.line([(x0 * T + 0.3 * T, gy * T), (x1 * T - 0.3 * T, gy * T)], fill=PAVING_LINE, width=max(1, round(k)))
        mk = [(x, y) for y, row in enumerate(rows) for x, ch in enumerate(row) if ch == "M"]
        if mk:
            x0, y0 = min(x for x, _ in mk), min(y for _, y in mk)
            for j in range(len({x for x, _ in mk})):
                bx = (x0 + j) * T
                by = y0 * T
                d.rectangle((bx + 0.12 * T, by + 0.75 * T, bx + 0.88 * T, by + 1.7 * T), fill=COUNTER)
                for s_ in range(4):
                    col = AWNING if s_ % 2 == 0 else AWNING_2
                    d.rectangle((bx + 0.05 * T + s_ * 0.225 * T, by + 0.2 * T, bx + 0.05 * T + (s_ + 1) * 0.225 * T,
                                 by + 0.8 * T), fill=col)
                d.line([(bx + 0.05 * T, by + 0.8 * T), (bx + 0.95 * T, by + 0.8 * T)], fill=mix(AWNING, INK, 0.3),
                       width=max(1, round(2 * k)))
        gr = [(x, y) for y, row in enumerate(rows) for x, ch in enumerate(row) if ch == "G"]
        if gr:
            x0, y0 = min(x for x, _ in gr), min(y for _, y in gr)
            x1, y1 = max(x for x, _ in gr) + 1, max(y for _, y in gr) + 1
            d.rectangle((x0 * T + 0.1 * T, y0 * T + 0.75 * T, x1 * T - 0.1 * T, y1 * T - 0.1 * T), fill=BARN)
            d.polygon([(x0 * T, y0 * T + 0.85 * T), ((x0 + x1) / 2 * T, y0 * T + 0.1 * T), (x1 * T, y0 * T + 0.85 * T)],
                      fill=BARN_ROOF)
            d.rectangle(((x0 + x1) / 2 * T - 0.28 * T, y1 * T - 0.75 * T, (x0 + x1) / 2 * T + 0.28 * T, y1 * T - 0.1 * T),
                        fill=mix(BARN_ROOF, INK, 0.2))
            g = snap.get("g", 0)                                   # the granary's store, as a heap beside it
            if g > 0:
                hgt = min(1.0, math.sqrt(g / 120)) * 0.9 * T
                cx = x1 * T + 0.05 * T
                d.pieslice((cx - hgt, y1 * T - 0.1 * T - hgt, cx + hgt, y1 * T - 0.1 * T + hgt), 180, 270, fill=RIPE)
        gy = [(x, y) for y, row in enumerate(rows) for x, ch in enumerate(row) if ch == "+"]
        if gy:
            x0, y0 = min(x for x, _ in gy), min(y for _, y in gy)
            x1, y1 = max(x for x, _ in gy) + 1, max(y for _, y in gy) + 1
            d.rounded_rectangle((x0 * T + 0.05 * T, y0 * T + 0.05 * T, x1 * T - 0.05 * T, y1 * T - 0.05 * T),
                                radius=0.2 * T, outline=FENCE, width=max(1, round(2 * k)))
            dead = [e for e in self.run.events if e["kind"] == "death" and e["tick"] <= snap["t"]]
            cols = 2 * (x1 - x0)
            for j, e in enumerate(dead[:4 * (x1 - x0) * (y1 - y0)]):
                cx = x0 * T + (0.5 + j % cols) * T / 2 + 0.05 * T
                cy = y0 * T + (0.55 + j // cols) * T / 2 * 0.95
                w, h = 0.17 * T, 0.22 * T
                d.rounded_rectangle((cx - w, cy - h, cx + w, cy + h), radius=0.08 * T,
                                    fill=mix(GRAVE, self.run.color(e["who"]), 0.25))
        # fields: bare earth to green to gold as they ripen
        crop = snap.get("f", "")
        for j, (x, y) in enumerate(run.fields):
            v = int(crop[j]) / 9 if j < len(crop) else 0
            col = mix(SOIL, SPROUT, v / 0.6) if v < 0.6 else mix(SPROUT, RIPE, (v - 0.6) / 0.4)
            box = self.r(x, y, 0.05)
            d.rounded_rectangle(box, radius=0.12 * T, fill=col)
            for f_ in range(3):
                yy = box[1] + (f_ + 1) * (box[3] - box[1]) / 4
                d.line([(box[0] + 0.1 * T, yy), (box[2] - 0.1 * T, yy)], fill=mix(col, INK, 0.07),
                       width=max(1, round(1.5 * k)))
        # well
        for y, row in enumerate(rows):
            for x, ch in enumerate(row):
                if ch == "W":
                    cx, cy = (x + 0.5) * T, (y + 0.5) * T
                    d.ellipse((cx - 0.42 * T, cy - 0.42 * T, cx + 0.42 * T, cy + 0.42 * T), fill=STONE)
                    d.ellipse((cx - 0.27 * T, cy - 0.27 * T, cx + 0.27 * T, cy + 0.27 * T), fill=WELL_WATER)
                    d.ellipse((cx - 0.12 * T, cy - 0.17 * T, cx - 0.02 * T, cy - 0.09 * T), fill=WATER_LINE)
        # trees
        for y, row in enumerate(rows):
            for x, ch in enumerate(row):
                if ch == "T":
                    cx, cy = (x + 0.5) * T, (y + 0.5) * T
                    r = 0.44 * T
                    d.ellipse((cx - r + 0.07 * T, cy - r + 0.1 * T, cx + r + 0.07 * T, cy + r + 0.1 * T), fill=SHADOW)
                    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=TREE)
                    d.ellipse((cx - r * 0.55, cy - r * 0.6, cx + r * 0.25, cy + r * 0.15), fill=TREE_LIGHT)
        # houses, roof in the colour of whoever lives there
        for hx, hy in run.homes:
            who = run.owner((hx, hy), snap["t"])
            roof = mix(run.color(who), (255, 255, 255), 0.15) if who is not None else EMPTY_ROOF
            x0, y0 = hx * T - 0.1 * T, hy * T - 0.1 * T
            S_ = 1.2 * T
            d.rectangle((x0 + 0.16 * S_ + 0.05 * T, y0 + 0.45 * S_ + 0.07 * T, x0 + 0.84 * S_ + 0.05 * T,
                         y0 + 0.95 * S_ + 0.07 * T), fill=SHADOW)
            d.rectangle((x0 + 0.16 * S_, y0 + 0.45 * S_, x0 + 0.84 * S_, y0 + 0.95 * S_), fill=HOUSE,
                        outline=HOUSE_EDGE, width=max(1, round(1.5 * k)))
            d.polygon([(x0 + 0.06 * S_, y0 + 0.5 * S_), (x0 + 0.5 * S_, y0 + 0.08 * S_), (x0 + 0.94 * S_, y0 + 0.5 * S_)],
                      fill=roof)
            d.rectangle((x0 + 0.42 * S_, y0 + 0.68 * S_, x0 + 0.58 * S_, y0 + 0.95 * S_), fill=mix(HOUSE_EDGE, INK, 0.25))

    # -- people ------------------------------------------------------------
    def positions(self, tf: float):
        """Interpolated positions at fractional snapshot index tf: {id: (x, y, act)} in tile units."""
        i = int(math.floor(tf))
        a, b = self.run.snap(i), self.run.snap(i + 1)
        u = tf - i
        u = u * u * (3 - 2 * u)
        pb = {p[0]: p for p in b["p"]}
        out = {}
        for p in a["p"]:
            x, y = p[1], p[2]
            q = pb.get(p[0])
            if q is not None and abs(q[1] - x) + abs(q[2] - y) <= 8:
                x, y = x + (q[1] - x) * u, y + (q[2] - y) * u
            act = ACTS[p[3]] if p[3] < len(ACTS) else "idle"
            home = tuple(self.run.people[p[0]]["home"])
            inside = act in ("sleep", "home") and (p[1], p[2]) == home and (q is None or (q[1], q[2]) == home)
            out[p[0]] = (x, y, act, inside)
        return out

    def frame(self, tf: float, video_t: float = 0.0, rate: float = 1.0) -> Image.Image:
        """The town at fractional snapshot index tf. rate = snapshots per output frame (smooths night at speed)."""
        run, T, ss = self.run, self.tile * self.ss, self.ss
        i = int(math.floor(tf))
        snap = run.snap(i)
        img = self.scene(i).copy()
        d = ImageDraw.Draw(img)
        pos = self.positions(tf)
        visible = {pid: v for pid, v in pos.items() if not v[3]}
        # spread people who share a tile
        spots = {}
        for pid in sorted(visible):
            x, y = visible[pid][0], visible[pid][1]
            key = (round(x * 2), round(y * 2))
            spots.setdefault(key, []).append(pid)
        draw_xy = {}
        for key, ids in spots.items():
            for j, pid in enumerate(ids):
                x, y = visible[pid][0], visible[pid][1]
                if len(ids) > 1:
                    ang = 2 * math.pi * j / len(ids) + 0.5
                    x += 0.4 * math.cos(ang)
                    y += 0.4 * math.sin(ang)
                draw_xy[pid] = ((x + 0.5) * T, (y + 0.5) * T)
        k = self.k * ss
        if rate > 0.25:                    # motion streaks: a thin tapering tail over the last frame of travel
            steps = [tf - rate * 0.9 * j / 4 for j in range(1, 5)]
            past = [self.positions(max(0.0, t_)) for t_ in steps]
            for pid, (cx, cy) in draw_xy.items():
                pts = [(cx, cy)]
                ox, oy = cx - (visible[pid][0] + 0.5) * T, cy - (visible[pid][1] + 0.5) * T
                for pp in past:
                    if pid not in pp or pp[pid][3]:
                        break
                    x_, y_ = pp[pid][0], pp[pid][1]
                    if abs(x_ - visible[pid][0]) + abs(y_ - visible[pid][1]) > 7:
                        break
                    pts.append(((x_ + 0.5) * T + ox, (y_ + 0.5) * T + oy))
                if len(pts) < 2 or math.hypot(pts[-1][0] - cx, pts[-1][1] - cy) < 0.4 * T:
                    continue
                base = run.color(pid)
                for j in range(len(pts) - 1, 0, -1):        # tail first, thinner and paler
                    u = j / (len(pts) - 1)
                    col = mix(base, GRASS, 0.55 + 0.35 * u)
                    d.line([pts[j], pts[j - 1]], fill=col, width=max(2, round((0.16 - 0.1 * u) * T)))
        if self.links and snap.get("e"):
            friend = Image.new("L", img.size, 0)
            feud = Image.new("L", img.size, 0)
            df, dx_ = ImageDraw.Draw(friend), ImageDraw.Draw(feud)
            for a_, b_, w in snap["e"]:
                if a_ in draw_xy and b_ in draw_xy:
                    p0, p1 = draw_xy[a_], draw_xy[b_]
                    if w < 0:
                        self.dashed(dx_, p0, p1, 255, max(2, round(3 * k)), 0.22 * T)
                    elif math.hypot(p1[0] - p0[0], p1[1] - p0[1]) < 7 * T:     # friends close by
                        df.line([p0, p1], fill=170, width=max(1, round((1.2 + 4 * (w - 0.35)) * k)))
            img.paste(FRIEND, (0, 0), friend)
            img.paste(FEUD, (0, 0), feud)
        img = img.reduce(ss) if ss > 1 else img
        # night: averaged over the hours this frame covers, so fast time doesn't flicker
        span = min(rate * 30, 9.0)            # at most a few hours: a soft day-night pulse, never a strobe
        base = snap["t"] + run.start_hour + (tf - i)
        if span > 3:
            dk = float(np.mean([darkness(base + o) for o in np.linspace(-span / 2, span / 2, 13)]))
        else:
            dk = darkness(base)
        if dk > 0.001:
            arr = np.asarray(img, np.float32)
            mul = 1 - dk * (1 - np.array(NIGHT, np.float32))
            img = Image.fromarray(np.clip(arr * mul + 0.5, 0, 255).astype(np.uint8))
            glow = self.glow_sprite()
            m = glow.point(lambda v: int(v * dk))
            solid = Image.new("RGB", glow.size, GLOW)
            t1 = self.tile
            for pid, v in pos.items():
                if v[3]:                                         # someone is home: the window is lit
                    hx, hy = run.people[pid]["home"]
                    cx, cy = (hx + 0.5) * t1, (hy + 0.62) * t1
                    img.paste(solid, (round(cx - glow.size[0] / 2), round(cy - glow.size[1] / 2)), m)
        xy = {pid: (x / ss, y / ss) for pid, (x, y) in draw_xy.items()}
        dim = 1 - 0.35 * dk
        for pid, (cx, cy) in sorted(xy.items(), key=lambda kv: kv[1][1]):
            spr, mask = self.person_sprite(pid, dim)
            img.paste(spr, (round(cx - spr.size[0] / 2), round(cy - spr.size[1] / 2)), mask)
            act = visible[pid][2]
            if act in ("work", "store", "take", "give", "share", "feast", "steal"):
                b, bm = self.badge_sprite(act == "steal")
                R = 0.42 * self.tile
                img.paste(b, (round(cx + 0.7 * R - b.size[0] / 2), round(cy - 0.75 * R - b.size[1] / 2)), bm)
        self.bubbles(img, snap, tf, video_t, xy)
        return img

    def person_sprite(self, pid, dim=1.0):
        """A person: a disc in their colour with a white ring, their initial, and a soft shadow (anti-aliased)."""
        key = (pid, round(dim, 2))
        cache = self.__dict__.setdefault("_sprites", {})
        if key in cache:
            return cache[key]
        q = 4
        R = 0.42 * self.tile
        n = int(2 * R + 0.5 * self.tile) // 2 * 2 + 2
        big = Image.new("RGBA", (n * q, n * q), (0, 0, 0, 0))
        d = ImageDraw.Draw(big)
        c = n * q / 2
        Rq, ring = R * q, 2.2 * self.k * q
        sh = (60, 70, 60, 70)
        d.ellipse((c - Rq + 0.05 * self.tile * q, c - Rq + 0.09 * self.tile * q,
                   c + Rq + 0.05 * self.tile * q, c + Rq + 0.09 * self.tile * q), fill=sh)
        d.ellipse((c - Rq - ring, c - Rq - ring, c + Rq + ring, c + Rq + ring), fill=(255, 255, 255, 255))
        col = tuple(round(v * dim) for v in self.run.color(pid))
        d.ellipse((c - Rq, c - Rq, c + Rq, c + Rq), fill=col + (255,))
        f = font(round(self.tile * 0.52 * q), self.bold_path)
        d.text((c, c + 0.02 * self.tile * q), self.run.name(pid)[0], font=f, fill=(255, 255, 255, 255), anchor="mm")
        small = big.resize((n, n), Image.LANCZOS)
        cache[key] = (small.convert("RGB"), small.getchannel("A"))
        return cache[key]

    def badge_sprite(self, red=False):
        cache = self.__dict__.setdefault("_badges", {})
        if red in cache:
            return cache[red]
        q, r = 4, 0.13 * self.tile
        n = int(2 * r + 6) // 2 * 2 + 2
        big = Image.new("RGBA", (n * q, n * q), (0, 0, 0, 0))
        d = ImageDraw.Draw(big)
        c = n * q / 2
        d.ellipse((c - r * q - 1.5 * q, c - r * q - 1.5 * q, c + r * q + 1.5 * q, c + r * q + 1.5 * q), fill=(255, 255, 255, 255))
        d.ellipse((c - r * q, c - r * q, c + r * q, c + r * q), fill=(FEUD if red else RIPE) + (255,))
        small = big.resize((n, n), Image.LANCZOS)
        cache[red] = (small.convert("RGB"), small.getchannel("A"))
        return cache[red]

    def glow_sprite(self):
        if getattr(self, "_glow", None) is None:
            n = max(8, round(self.tile * 1.7)) // 2 * 2
            yy, xx = np.mgrid[0:n, 0:n] - (n - 1) / 2
            r = np.sqrt(xx ** 2 + yy ** 2) / (n / 2)
            a = np.clip(np.exp(-(r / 0.42) ** 2) * 0.75 + np.where(r < 0.16, 0.6, 0.0), 0, 1)
            self._glow = Image.fromarray((a * 255).astype(np.uint8), "L")
        return self._glow

    @staticmethod
    def dashed(d, p0, p1, col, width, dash):
        x0, y0 = p0
        x1, y1 = p1
        L = math.hypot(x1 - x0, y1 - y0)
        if L < 1:
            return
        n = max(1, int(L / dash))
        for j in range(0, n, 2):
            a, b = j / n, min(1, (j + 1) / n)
            d.line([(x0 + (x1 - x0) * a, y0 + (y1 - y0) * a), (x0 + (x1 - x0) * b, y0 + (y1 - y0) * b)],
                   fill=col, width=width)

    # -- speech bubbles ------------------------------------------------------
    def bubbles(self, img, snap, tf, video_t, xy):
        run = self.run
        tick = snap["t"]
        if self.last_tick is None or tick < self.last_tick:
            self.last_tick = tick - 1
            self.active = {}
        for t in range(self.last_tick + 1, tick + 1):
            for r in run.talk.get(t, []):
                pr = PRIORITY.get(r["topic"], 1)
                cur = self.active.get(r["who"])
                if cur is None or pr >= cur[2] or video_t - cur[1] > self.bubble_seconds * 0.6:
                    self.active[r["who"]] = [r["text"], video_t, pr, t]
        self.last_tick = tick
        # expire, keep the most important few among people who are visible
        live = {w: v for w, v in self.active.items() if video_t - v[1] <= self.bubble_seconds and w in xy}
        self.active = {w: v for w, v in self.active.items() if video_t - v[1] <= self.bubble_seconds}
        show = sorted(live.items(), key=lambda kv: (-kv[1][2], -kv[1][1]))[: self.max_bubbles]
        d = ImageDraw.Draw(img)
        placed = []
        R = 0.42 * self.tile
        people = [(x - R - 3, y - R - 3, x + R + 3, y + R + 3) for x, y in xy.values()]
        for who, (text, born, pr, t) in sorted(show, key=lambda kv: kv[1][1]):
            age = video_t - born
            self.bubble(d, img.size[0], xy[who], text, run.color(who), placed, people)

    def bubble(self, d, S, at, text, col, placed, people=()):
        f = self.f_bubble
        pad = 0.45 * self.bubble_px
        maxw = 0.46 * S
        limit = maxw - 2 * pad
        lines = []
        for word in text.split():
            longer = f"{lines[-1]} {word}" if lines else word
            if lines and d.textlength(longer, font=f) <= limit:
                lines[-1] = longer
            else:
                lines.append(word)
        if len(lines) > 3:
            lines = lines[:3]
            lines[-1] = lines[-1].rstrip(".,") + "..."
        lh = self.bubble_px * 1.22
        w = max(d.textlength(l, font=f) for l in lines) + 2 * pad + 0.5 * self.bubble_px
        h = lh * len(lines) + 1.3 * pad
        x, y = at
        R = 0.42 * self.tile
        gap = 0.35 * self.bubble_px
        spot = None
        cands = []
        for fx in (0.3, 0.85, 0.05, 0.55):
            for above in (True, False):
                bx = min(max(6, x - w * fx), S - w - 6)
                by = y - R - gap - h if above else y + R + gap
                if 6 <= by and by + h <= S - 6:
                    cands.append((bx, by))

        def hits(bx, by, rects, pad=4):
            return sum(1 for q in rects if bx < q[2] + pad and bx + w + pad > q[0] and by < q[3] + pad and by + h + pad > q[1])
        free = [c for c in cands if not hits(*c, placed)]
        if free:                                    # of the spots clear of other bubbles, cover the fewest people
            spot = min(free, key=lambda c: (hits(*c, people, 0), cands.index(c)))
        if spot is None:
            return
        bx, by = spot
        placed.append((bx, by, bx + w, by + h))
        rr = min(h / 2, 0.55 * self.bubble_px)
        shadow = (bx + 2, by + 3, bx + w + 2, by + h + 3)
        d.rounded_rectangle(shadow, radius=rr, fill=mix((255, 255, 255), INK, 0.18))
        d.rounded_rectangle((bx, by, bx + w, by + h), radius=rr, fill=(255, 255, 255))
        tip_y = by + h if by < y else by
        tx = min(max(x, bx + rr + 4), bx + w - rr - 4)
        if by < y:
            d.polygon([(tx - 0.3 * self.bubble_px, tip_y - 1), (tx + 0.3 * self.bubble_px, tip_y - 1),
                       (x, y - R - 2)], fill=(255, 255, 255))
        else:
            d.polygon([(tx - 0.3 * self.bubble_px, tip_y + 1), (tx + 0.3 * self.bubble_px, tip_y + 1),
                       (x, y + R + 2)], fill=(255, 255, 255))
        d.rounded_rectangle((bx + 0.3 * pad, by + 0.5 * pad, bx + 0.3 * pad + 0.22 * self.bubble_px,
                             by + h - 0.5 * pad), radius=0.11 * self.bubble_px, fill=col)
        for j, l in enumerate(lines):
            d.text((bx + pad + 0.35 * self.bubble_px, by + 0.65 * pad + j * lh), l, font=f, fill=INK)


class Strip:
    """A panel under the map: the day and season, the people, the customs and the vitals so far."""

    def __init__(self, run: Run, width: int, height: int, font_path: str | None = None):
        self.run, self.w, self.h = run, width, height
        k = width / 1080
        self.k = k
        self.f = font(round(22 * k), font_path)
        self.f_big = font(round(30 * k), font_path)
        self.pad = 22 * k

    def image(self, tf: float) -> Image.Image:
        run, k, pad = self.run, self.k, self.pad
        i = int(math.floor(tf))
        snap = run.snap(i)
        img = Image.new("RGB", (self.w, self.h), PANEL)
        d = ImageDraw.Draw(img)
        hours = snap["t"] + run.start_hour
        n = len(snap["p"])
        live = sorted(snap.get("c", []), key=lambda c: -c[1])
        feuds = sum(1 for e in snap.get("e", []) if e[2] < 0)
        x_split = self.w * 0.64
        d.text((pad, pad * 0.6), f"Day {hours // 24}   {hours % 24:02d}:00   {snap['s']}", font=self.f_big, fill=INK)
        facts = f"{n} people   {len(live)} custom{'s' * (len(live) != 1)}" + (f"   {feuds} feud{'s' * (feuds != 1)}" if feuds else "")
        y = pad * 0.6 + 44 * k
        d.text((pad, y), facts, font=self.f, fill=SOFT_INK)
        y += 36 * k
        for cid, holders in live[:2]:
            text = f"{holders} of {n} keep: " + run.customs.get(cid, {}).get("text", f"c{cid}")
            while d.textlength(text, font=self.f) > x_split - 2 * pad and len(text) > 10:
                text = text[:-2].rstrip() + "."
            d.text((pad, y), text, font=self.f, fill=INK)
            y += 30 * k
        # sparklines over the whole run, drawn up to now
        v = run.vitals
        x0, x1 = x_split + 120 * k, self.w - pad
        series = [("population", "people", (90, 110, 140)), ("top_custom_share", "top custom", (217, 128, 105)),
                  ("mean_trust", "trust", (110, 160, 120))]
        top, bot = pad * 0.7, self.h - pad * 0.7
        rowh = (bot - top) / len(series)
        j = int(np.searchsorted(v["tick"], snap["t"], side="right"))
        for s_, (name, label, col) in enumerate(series):
            vals = v[name]
            lo, hi = float(vals.min()), float(vals.max())
            hi = hi if hi > lo else lo + 1
            y0 = top + s_ * rowh
            ys = y0 + rowh * 0.85 - (vals - lo) / (hi - lo) * rowh * 0.7
            xs = x0 + np.arange(len(vals)) / max(1, len(vals) - 1) * (x1 - x0)
            step = max(1, len(xs) // int(x1 - x0))
            pts = list(zip(xs[::step], ys[::step]))
            d.line(pts, fill=mix(col, PANEL, 0.75), width=max(1, round(2 * k)))
            if j > 1:
                d.line(pts[: max(2, j // step)], fill=col, width=max(1, round(2.5 * k)))
            d.text((x0 - 12 * k, y0 + rowh * 0.5), label, font=self.f, fill=SOFT_INK, anchor="rm")
        return img


def chart(run: Run, out: Path, w: int = 1200, panel: int = 200) -> None:
    """Stacked line charts of vitals.csv for LIFE.md."""
    v = run.vitals
    panels = [("people and customs", [("population", (90, 110, 140)), ("customs", (217, 128, 105))]),
              ("share keeping the top custom, mean trust",
               [("top_custom_share", (217, 128, 105)), ("mean_trust", (110, 160, 120))]),
              ("wealth inequality (Gini)", [("wealth_gini", (150, 110, 170))]),
              ("food in store (grain)", [("food_stock", (196, 160, 60)), ("granary", (166, 118, 90))])]
    pad, top = 70, 34
    img = Image.new("RGB", (w, len(panels) * (panel + top) + 40), PANEL)
    d = ImageDraw.Draw(img)
    f = font(15)
    t = v["tick"] / 24
    span = max(t[-1] - t[0], 1)
    for k, (title, series) in enumerate(panels):
        y0 = k * (panel + top) + top
        lo = min(min(v[c].min() for c, _ in series), 0)
        hi = max(v[c].max() for c, _ in series)
        hi = hi if hi > lo else lo + 1
        def yy(val):
            return y0 + panel - (val - lo) / (hi - lo) * panel
        d.text((pad, y0 - top + 8), title, fill=INK, font=f)
        x = pad + d.textlength(title, font=f) + 40
        for name, col in series:
            d.line([(x, y0 - top + 18), (x + 24, y0 - top + 18)], fill=col, width=3)
            d.text((x + 30, y0 - top + 8), name, fill=col, font=f)
            x += 30 + d.textlength(name, font=f) + 24
        d.line([(pad, y0), (pad, y0 + panel), (w - 20, y0 + panel)], fill=(180, 180, 180))
        d.text((6, y0 - 8), f"{hi:.3g}", fill=SOFT_INK, font=f)
        d.text((6, y0 + panel - 8), f"{lo:.3g}", fill=SOFT_INK, font=f)
        step = max(1, len(t) // (w - pad - 20))
        xs = pad + (t[::step] - t[0]) / span * (w - pad - 20)
        for name, col in series:
            d.line(list(zip(xs, yy(v[name][::step]))), fill=col, width=2)
    d.text((pad, img.height - 26), f"day {t[0]:.0f} to {t[-1]:.0f}", fill=SOFT_INK, font=f)
    img.save(out)


def main():
    ap = argparse.ArgumentParser(description="Render a recorded town to MP4 or GIF.")
    ap.add_argument("run", nargs="?", help="run folder (default: the latest in runs/)")
    ap.add_argument("-o", "--out", help="output file, .mp4 or .gif (default: <run>/life.mp4)")
    ap.add_argument("--size", type=int, help="width in pixels (default 720; 400 for a GIF)")
    ap.add_argument("--speed", type=float, help="hours of town time per second of video (default 40; 192 for a GIF)")
    ap.add_argument("--from-day", type=float, default=0, help="start at this day")
    ap.add_argument("--days", type=float, help="how many days to show (default: all)")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--crf", type=int, default=23, help="MP4 quality: lower is better and bigger (default 23)")
    ap.add_argument("--font", help="a .ttf font file for the text (default: a system font or Pillow's own)")
    ap.add_argument("--no-strip", action="store_true", help="only the map, no panel")
    ap.add_argument("--still", type=float, metavar="HOUR", help="save the town at this hour as a PNG instead")
    ap.add_argument("--chart", action="store_true", help="save a chart of vitals.csv as vitals.png instead")
    args = ap.parse_args()

    run_dir = Path(args.run) if args.run else latest_run("runs")
    if run_dir is None or not (run_dir / "run.json").exists():
        sys.exit("No run found. Make one first:  python live.py")
    run = Run(run_dir)
    if args.chart:
        out = run_dir / "vitals.png"
        chart(run, out)
        print(f"Saved {out}")
        return
    out = Path(args.out) if args.out else run_dir / ("life.mp4" if args.still is None else f"still_{args.still:g}.png")
    if args.out and not out.is_absolute() and out.parent == Path("."):
        out = run_dir / out                              # a bare file name goes into the run folder
    gif = out.suffix.lower() == ".gif"
    size = args.size or (400 if gif else 1080 if args.still is not None else 720)
    size -= size % 2
    fps = 15 if gif else args.fps
    speed = args.speed or (192 if gif else 40)
    painter = Painter(run, size, font_path=args.font, bubbles=2 if size < 600 else 3,
                      bubble_px=max(13, 26 * size / 1080) if size >= 600 else 15)
    strip = None if args.no_strip else Strip(run, size, round(size * 0.2) // 2 * 2, font_path=args.font)

    def frame(tf, vt, rate):
        img = painter.frame(tf, vt, rate)
        if strip:
            full = Image.new("RGB", (size, size + strip.h), PANEL)
            full.paste(img, (0, 0))
            full.paste(strip.image(tf), (0, size))
            img = full
        return img

    if args.still is not None:
        tf = args.still - run.t0
        frame(tf, 0.0, 1 / 30).save(out)
        print(f"Saved {out} (hour {args.still:g}, day {(args.still + run.start_hour) // 24:.0f})")
        return
    first = max(0.0, args.from_day * 24 - run.start_hour - run.t0)
    last = run.n - 1.001 if args.days is None else min(run.n - 1.001, first + args.days * 24)
    rate = speed / fps
    total = int((last - first) / rate) + 1
    print(f"Rendering {total} frames ({total / fps:.0f} s at {speed:g} town hours per second) of {run_dir} to {out}")
    t0 = time.time()
    with VideoWriter(out, fps=fps, crf=args.crf) as vw:
        for f in range(total):
            vw.add(frame(first + f * rate, f / fps, rate))
            if f % 150 == 0:
                print(f"  frame {f}/{total}  day {(first + f * rate + run.start_hour) / 24:.1f}  "
                      f"{time.time() - t0:.0f} s", flush=True)
    path = vw.path
    print(f"Done in {time.time() - t0:.0f} s: {path} ({path.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
