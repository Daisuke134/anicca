"""Walking-guidance replies for manager chat (anicca-ops #1412, owner direction 12/10).

The relay (apps/api/src/routes/manager.js) attaches the caller's own latest
location fix to /manager/chat as body['location']; this module turns a
direction request into a relative-direction reply (straight / right / left /
back — the owner cannot read compass bearings, so no compass output, ever).

Method: relative bearing = great-circle bearing to the destination minus the
walker's own heading/course (heading from the fix; course from the recent
trail when heading is missing). Structure follows the bearing-minus-heading
approach of IMAIA (https://arxiv.org/abs/2507.06993) and relative-direction
guidance for pedestrians (https://www.csc.kth.se/~jboye/publications/Agile_final.pdf).
HOW only; no numbers borrowed.

Hard rules:
- Only the caller's own location (the proxy attaches it server-side; the
  request body cannot select another subject).
- Honest fallbacks: no location yet, stale fix, unknown heading, unknown
  destination are answered honestly, never with a guessed direction.
- Guidance never blocks the chat path: every failure returns None so the
  caller falls back to the normal companion reply.
"""
import json
import math
import re
import time
import urllib.parse
import urllib.request

# --- intent and destination parsing -------------------------------------

_INTENT_RE = re.compile(r'案内|道案内|ナビ|行き方|行きたい|連れて|directions|navigate|take me|walk to|guide me', re.I)
_FOLLOWUP_RE = re.compile(r'次は|あとど|どっち|どのくらい|まだ|着い|到着|もうすぐ|next\b|there yet|which way|how much', re.I)
_DEST_RES = [
    re.compile(r'([^\s、。!?,.]{2,30}?)(?:まで|へ|に)(?:歩|案内|行きたい|行く|行っ|ナビ|連れて)'),
    re.compile(r'(?:directions to|take me to|guide me to|walk to|navigate to)\s+([^\n.?!]{2,60})', re.I),
]
_ARRIVE_RE = re.compile(r'着いた|到着した|ついた|arrived|i\'m here', re.I)

# --- geocoding (Nominatim; destination text only, never the user) --------

_GEOCODE_CACHE = {}
_GEOCODE_UA = 'anicca-walking-guidance/1.0 (contact: keiodaisuke@gmail.com)'


def _geocode(name):
    """(lat, lon) for a place name, or None. Nominatim, 5s cap, cached."""
    if name in _GEOCODE_CACHE:
        return _GEOCODE_CACHE[name]
    url = ('https://nominatim.openstreetmap.org/search?format=json&limit=1&accept-language=ja&q='
           + urllib.parse.quote(name))
    try:
        req = urllib.request.Request(url, headers={'User-Agent': _GEOCODE_UA})
        with urllib.request.urlopen(req, timeout=5) as resp:
            hits = json.loads(resp.read().decode('utf-8'))
        if hits:
            out = (float(hits[0]['lat']), float(hits[0]['lon']))
        else:
            out = None
    except Exception:
        out = None
    if len(_GEOCODE_CACHE) > 500:
        _GEOCODE_CACHE.clear()
    _GEOCODE_CACHE[name] = out
    return out


# --- geo math ------------------------------------------------------------

def _haversine_m(lat1, lon1, lat2, lon2):
    r = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def _bearing_deg(lat1, lon1, lat2, lon2):
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dl = math.radians(lon2 - lon1)
    y = math.sin(dl) * math.cos(p2)
    x = math.cos(p1) * math.sin(p2) - math.sin(p1) * math.cos(p2) * math.cos(dl)
    return (math.degrees(math.atan2(y, x)) + 360.0) % 360.0


def _relative_word(rel_deg):
    """Relative bearing to the owner's vocabulary: まっすぐ/右/左/戻る方向。"""
    d = ((rel_deg + 180.0) % 360.0) - 180.0
    if abs(d) <= 45:
        return 'まっすぐ'
    if 45 < d <= 135:
        return '右'
    if -135 <= d < -45:
        return '左'
    return '戻る方向'


def _dist_text(m):
    if m < 1000:
        return '約%d m' % int(round(m / 10.0) * 10)
    return '約%.1f km' % (m / 1000.0)


# --- per-subject guidance session -----------------------------------------

_sessions = {}
_STALE_AFTER_S = 180
_ARRIVE_M = 40.0
_NEAR_M = 90.0


def _session(owner):
    s = _sessions.get(owner)
    if s and time.time() - s['at'] < 3600:
        return s
    return None


def _save_session(owner, name, lat, lon):
    if len(_sessions) > 10000:
        _sessions.clear()
    _sessions[owner] = {'name': name, 'lat': lat, 'lon': lon, 'at': time.time()}


def _clear_session(owner):
    _sessions.pop(owner, None)


# --- fix helpers ----------------------------------------------------------

def _fix_lat_lon(fix):
    try:
        lat, lon = float(fix['lat']), float(fix['lon'])
    except (KeyError, TypeError, ValueError):
        return None
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        return None
    return lat, lon


def _fix_age_s(fix):
    raw = fix.get('received_at') or fix.get('observed_at')
    if not isinstance(raw, str):
        return None
    try:
        from datetime import datetime, timezone
        dt = datetime.fromisoformat(raw.replace('Z', '+00:00'))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return time.time() - dt.timestamp()
    except ValueError:
        return None


def _heading_deg(fix):
    """Facing direction: the fix's own heading first, else course from the trail."""
    h = fix.get('heading')
    if isinstance(h, (int, float)) and 0 <= h < 360:
        return float(h)
    trail = fix.get('trail')
    if isinstance(trail, list) and len(trail) >= 2:
        pts = [_fix_lat_lon(p) for p in trail if isinstance(p, dict)]
        pts = [p for p in pts if p]
        if len(pts) >= 2:
            (lat1, lon1), (lat2, lon2) = pts[-2], pts[-1]
            if _haversine_m(lat1, lon1, lat2, lon2) >= 3:  # noise floor
                return _bearing_deg(lat1, lon1, lat2, lon2)
    return None


# --- main entry -----------------------------------------------------------

def maybe_reply(owner, message, location, geocode=None, now=None):
    """Return a walking-guidance reply string, or None to fall back to the LLM.

    owner: the caller's pseudonymous owner id (sessions are per-owner only).
    message: the chat text. location: body['location'] attached by the proxy,
    {lat, lon, heading?, trail?: [...]}.
    """
    geocode = geocode or _geocode
    text = (message or '').strip()
    if not text:
        return None
    now = time.time() if now is None else now

    is_start = bool(_INTENT_RE.search(text))
    is_followup = bool(_FOLLOWUP_RE.search(text))
    if not is_start and not is_followup:
        return None

    dest_name = None
    if is_start:
        for rx in _DEST_RES:
            m = rx.search(text)
            if m:
                dest_name = m.group(1).strip()
                break

    if _ARRIVE_RE.search(text) and _session(owner):
        _clear_session(owner)
        return '到着おつかれさま! ちゃんと歩けたね。えらいよ'

    sess = _session(owner)
    if dest_name is None:
        if is_followup and sess:
            dest_name = sess['name']
        else:
            return None  # no destination and no session: not ours, let the LLM answer

    # Location first: every location problem is answered honestly.
    latlon = _fix_lat_lon(location) if isinstance(location, dict) else None
    if latlon is None:
        return ('現在地がまだ届いていないみたい。設定で位置情報を「常に」許可して、'
                '少し歩いてから、もう一度聞いてね')
    age = _fix_age_s(location)
    if age is not None and age > _STALE_AFTER_S:
        return ('最後に受け取った現在地が少し古いみたい。'
                'アプリを開いて位置が新しくなってから、もう一度聞いてね')
    lat, lon = latlon

    dest = _sessions.get(owner) if (dest_name == (sess or {}).get('name')) else None
    if dest is None:
        geo = geocode(dest_name)
        if geo is None:
            return '「%s」が見つからなかったよ。駅名や建物名など、別の言い方でもう一度教えてね' % dest_name
        dest = {'name': dest_name, 'lat': geo[0], 'lon': geo[1]}
    _save_session(owner, dest['name'], dest['lat'], dest['lon'])

    dist = _haversine_m(lat, lon, dest['lat'], dest['lon'])
    if dist <= _ARRIVE_M:
        _clear_session(owner)
        return '到着だね! おつかれさま'
    if dist <= _NEAR_M:
        return 'もうすぐ到着だよ。%sはすぐそこ' % dest['name']

    bearing = _bearing_deg(lat, lon, dest['lat'], dest['lon'])
    heading = _heading_deg(location)
    if heading is None:
        return ('%sまでは %s だよ。いまの向きがまだ分からないから、'
                'まず歩き始めて、少ししたら「次は?」って聞いてね' % (dest['name'], _dist_text(dist)))
    word = _relative_word(bearing - heading)
    if is_followup:
        return 'いまは%sだよ。%sまで あと%s' % (word, dest['name'], _dist_text(dist))
    return '%sだよ。%sまで %s。そのまま進んでね' % (word, dest['name'], _dist_text(dist))
