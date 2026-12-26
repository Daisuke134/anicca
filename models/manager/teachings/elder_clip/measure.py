"""How did each post do? Reads Postiz, writes one row per post, prints the middle value by platform, account and format.
  POSTIZ_BIN=postiz python3 measure.py 2026-12-26 2027-01-02 OUT.json [platform,platform]
A number that Postiz does not return stays None. It is never written as 0."""
import collections, concurrent.futures as cf, datetime as dt, json, os, re, statistics as st, subprocess, sys
VIEW = ("Views", "Impressions", "Video Views", "Plays")
def cli(*a):
    r = subprocess.run([os.environ.get("POSTIZ_BIN", "postiz"), *a], capture_output=True, text=True, timeout=120, env=dict(os.environ, NODE_USE_ENV_PROXY="1")); m = re.search(r"^[\[{]", r.stdout, re.M)
    if r.returncode or not m: raise RuntimeError((r.stderr or r.stdout)[-200:])
    return json.loads(r.stdout[m.start():])
def kind(p):
    t = p.get("content", "")
    if "短い話です" in t or "A short talk from Anicca" in t: return "長老の動画"
    if "ことばです。絵は" in t or "Words from Anicca" in t: return "長老のスライド"
    if "文はアニッチャの書き下ろし" in t or "in our own words" in t: return "教えの景色"
    return "前からの投稿"
def number(d, names):
    if not isinstance(d, list): return None
    for x in d:
        if x.get("label") in names: return int(float(x["total"]))
def one(p):
    try: d = cli("analytics:post", p["id"], "-d", "30")
    except Exception: d = None
    return dict(id=p["id"], platform=p["pf"], account=p["ac"], kind=kind(p), at=p["publishDate"], url=p.get("releaseURL"), views=number(d, VIEW), likes=number(d, ("Likes",)), saves=number(d, ("Saves",)), shares=number(d, ("Shares", "Retweets")), text=p.get("content", "")[:60])
def table(rows, *keys):
    g = collections.defaultdict(list)
    for r in rows: g[tuple(r[k] for k in keys)].append(r["views"])
    out = []
    for k, v in g.items(): ok = [x for x in v if x is not None]; out.append((*k, len(v), len(ok), st.median(ok) if ok else None, max(ok) if ok else None))
    return sorted(out, key=lambda x: -(x[-2] if x[-2] is not None else -1))
if __name__ == "__main__":
    a, b, out = sys.argv[1:4]; only = sys.argv[4].split(",") if len(sys.argv) > 4 else None
    I = {i["id"]: i for i in cli("integrations:list")}; P = []
    d, end = dt.date.fromisoformat(a), dt.date.fromisoformat(b); P = cli("posts:list", "--startDate", f"{d}T00:00:00Z", "--endDate", f"{end}T00:00:00Z")["posts"]
    for p in P: i = I.get(p["integration"]["id"], {}); p["pf"], p["ac"] = i.get("identifier", "?").split("-")[0], i.get("profile", "?")
    P = [p for p in P if p["state"] == "PUBLISHED" and (not only or p["pf"] in only)]
    with cf.ThreadPoolExecutor(3) as e: R = list(e.map(one, P))
    json.dump(R, open(out, "w"), ensure_ascii=False, indent=1)
    for ks in (("platform", "kind"), ("platform", "account")):
        print("\t".join((*ks, "posts", "with views", "median", "best")))
        for r in table(R, *ks): print("\t".join(map(str, r)))
