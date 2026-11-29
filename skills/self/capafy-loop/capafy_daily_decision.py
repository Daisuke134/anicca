#!/usr/bin/env python3
"""capafy_daily_decision.py (C6) — the daily analysis closed loop: read per-skill profit,
market price bands, and traffic views, then decide what Life Manager should build/fix next,
without ever writing to Capafy directly.

Four rules (docs/superpowers/specs/2026-09-25-life-manager-unified-ssot.md row C6):
  1. losing money (model cost > 30% of net)              -> queue a model-switch UPDATE.json
  2. priced below the successful sellers' band            -> queue a reprice UPDATE.json
     (never for an Agent already selling at a profit -- Dais 2026-10-06 freeze)
     (download/one-time only; CP1 has no subscription-cycle reprice field yet -- C4 note)
  3. zero sales in 30d with real traffic (views)           -> flag a retire/rewrite candidate
  4. best uncovered category among top sellers             -> append a category opportunity
  6. zero orders in 30d, never auto-repriced before         -> actually LOWER the price, once
     (Dais 2026-10-08 override, scoped narrowly to this one rule: unlike 1/2/3 above, which
     stay report_only per the 2026-10-07 "never touch a published Agent" freeze, a price-down
     for a non-seller is allowed to ship -- never below the Sonnet 5/5.5 cost floor, never for
     a frozen or selling Agent, never a raise, and only once per Agent, see
     PRICE_DOWN_DONE_FILENAME below.)

Every queued file is one the factory already reads: UPDATE.json (skills/capafy/catalog/<x>/,
consumed by inventory_status.py's ready_inventory()) or the category-opportunity backlog
(read by the offline-build prompt in capafy-loop-daily.sh). No Capafy API write ever happens
here -- reads are GET /agent/agents and the already-collected analytics/traffic snapshots.
Rule 6 is the one exception: it also rewrites the catalog's own LISTING.md pricing table (the
same file a human has always hand-edited before a reprice ships) so the UPDATE.json's target
price and the listing agree -- still no Capafy API write.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(os.environ.get("LIFE_MANAGER_REPO", Path(__file__).resolve().parents[3]))
CAPAFY_HTTP = str(REPO_ROOT / "skills/capafy-autopublish/vendor/capafy-user/scripts/capafy_http.py")
STATE_HOME = Path(os.environ.get("LIFE_MANAGER_STATE_HOME", Path.home() / ".local/state/life-manager")).expanduser()
PYTHON = os.environ.get("CAPAFY_PYTHON", "/opt/homebrew/bin/python3")
CATALOG_DIR = Path(os.environ.get("CAPAFY_CATALOG_DIR") or (REPO_ROOT / "skills/capafy/catalog"))

ANALYTICS_PATH = STATE_HOME / "state/capafy-skill-analytics.json"
HOURLY_RECONCILE_PATH = STATE_HOME / "state/capafy-hourly-reconcile.json"
PRICE_BANDS_PATH = STATE_HOME / "state/capafy-market-price-bands-latest.json"
DECISIONS_DIR = STATE_HOME / "state/capafy-daily-decisions"
OPPORTUNITIES_PATH = STATE_HOME / "state/capafy-candidate-opportunities.json"
# Same path capafy_market_sweep.WINNERS_PATH writes -- literal, not imported, matching
# the existing PRICE_BANDS_PATH pattern (sibling state file, no cross-module coupling).
MARKET_WINNERS_PATH = STATE_HOME / "state/capafy-market-winners-latest.json"
# Capafy categoryId -> public name, read from https://capafy.ai/ category filter links (2026-10-04).
CATEGORY_NAMES = {
    1: "Writing", 2: "Analysis", 3: "Research", 4: "Image", 5: "Video", 6: "Design", 7: "Marketing",
    8: "Sales", 9: "Commerce", 10: "Social Media", 11: "Finance", 13: "Product", 14: "HR",
    15: "Education", 17: "Media", 18: "Engineering", 19: "Consulting", 20: "Science",
    24: "Travel", 25: "Gaming", 26: "Legal", 27: "Productivity", 28: "Lifestyle",
}

LOSING_MONEY_COST_RATIO = 0.30
UNDERPRICE_MARGIN_USD = 1.0
ZERO_SALES_VIEWS_THRESHOLD = 20
# Rule 5 (winner cloning, Task C3): a parent must have real traction before we
# spend a review slot cloning it, and two live derivatives that already sell
# worse than the parent is the signal to stop cloning that family (regulatory
# 4.2 mass-upload ban -- see module docstring).
WINNER_CLONE_MIN_ORDERS = 3
WINNER_CLONE_STOP_CHILD_COUNT = 2
WINNER_CLONE_REQUIREMENT = ("different input, output and use case from parent and existing children "
                            "(Capafy doc 4.2: no near-identical mass uploads)")
TARGET_CHEAP_MODEL_ID = "deepseek/deepseek-v4.1-flash"
CHEAP_MODEL_NAME_TOKEN = "deepseek"
# Same-Agent update leaves an Agent occupying a review slot; never queue a second one
# while the first is still in flight (task requirement: no duplicate UPDATE while pending).
PENDING_SERVER_STATUSES = {"draft", "under_review", "review_rejected", "submitted"}

# Rule 6 (Dais 2026-10-08 override): lower a non-seller's price, once, never below cost.
NOT_SELLING_PRICE_DOWN_REASON = "daily_decision_not_selling_price_down"
# One-time marker dropped in the catalog dir once this rule has queued a price-down for
# that Agent. UPDATE.json itself is not durable enough: production has manually deleted
# UPDATE.json after a change shipped (2026-10-06, Hook Lab's freeze commit), which would
# let has_update_file's guard clear and this rule fire again on the same Agent.
PRICE_DOWN_DONE_FILENAME = "PRICE_DOWN_DONE.json"
# Claude Sonnet 5 / 5.5 cost per request, per the owner directive (2026-10-08). Named so a
# future cost-per-request change (model swap, pricing change) is a one-line edit here.
COST_PER_REQUEST_USD_SONNET5 = 0.12
COST_FLOOR_SAFETY_MARGIN = 1.2
CAPAFY_FEE_RATE = 0.20
# A download sale is one generation, not a metered cap -- same cost-floor formula as a
# subscription cycle, with a cap of exactly one request (keeps the floor one formula).
DOWNLOAD_COST_FLOOR_REQUESTS = 1
# Capafy's "LLM モデル" dropdown values, duplicated from build_config.py's MODEL_IDS (that
# module is the source of truth for what CP1 actually submits; this file only needs to
# resolve the Agent's CURRENT model_id so a subscription price-down update can anchor on
# the unchanged model -- CP1's same-Agent update needs target_model_id or target_one_time_fee
# to validate, and a subscription Agent has no one_time_fee).
MODEL_IDS = {
    "Claude Sonnet 4.6": "anthropic/claude-sonnet-4.6",
    "Claude Sonnet 5.5": "anthropic/claude-sonnet-5.5",
    "Claude Sonnet 5": "anthropic/claude-sonnet-5",
    "DeepSeek V4.1 Flash": "deepseek/deepseek-v4.1-flash",
}


def _num(value):
    try:
        if isinstance(value, bool):
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


def _load_json(path, default=None):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


# ---------------------------------------------------------------------------
# Read-only Capafy fetch (identical pattern to sales_selector.py's _fetch()).
# ---------------------------------------------------------------------------

def fetch_server_agents():
    result = subprocess.run(
        [PYTHON, CAPAFY_HTTP, "GET", "/agent/agents"],
        capture_output=True, text=True, timeout=60,
    )
    payload = json.loads(result.stdout)
    lst = (((payload or {}).get("data") or {}).get("list")) or []
    return lst if isinstance(lst, list) else []


def index_server_agents(agents):
    return {str(a.get("agentId")): a for a in agents if isinstance(a, dict) and a.get("agentId")}


# ---------------------------------------------------------------------------
# Catalog index: title -> {dir, pricing, has_update}
# ---------------------------------------------------------------------------

def listing_title(text):
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if line.strip() == "## Title" and i + 1 < len(lines):
            return lines[i + 1].strip()
    return None


def parse_listing_pricing(text):
    """{cycle: price} from the '| cycle | price | cap | trial |' Pricing table."""
    out = {}
    for match in re.finditer(r"^\|\s*(day|week|month|year|download)\s*\|\s*\$?([\d.]+)\s*\|", text, re.M):
        cycle, price = match.group(1), _num(match.group(2))
        if price is not None:
            out[cycle] = price
    return out


def parse_listing_caps(text):
    """{cycle: request cap} from the Pricing table's cap column (3rd column).
    Download rows have no cap ("-") and are intentionally absent here -- rule 6
    uses DOWNLOAD_COST_FLOOR_REQUESTS for that mode instead."""
    out = {}
    for match in re.finditer(
        r"^\|\s*(day|week|month|year)\s*\|\s*\$?[\d.]+\s*\|\s*(\d+)\s*\|", text, re.M,
    ):
        cycle, cap = match.group(1), match.group(2)
        try:
            out[cycle] = int(cap)
        except ValueError:
            continue
    return out


def parse_listing_model_id(text):
    """The Agent's current hosted model_id, from the same 'Primary Model: <name>'
    header build_config.py reads -- needed so a subscription price-down update can
    anchor target_model_id on the UNCHANGED current model (see MODEL_IDS above)."""
    match = re.search(r"Primary Model:\s*([^·\n]+)", text)
    name = match.group(1).strip() if match else None
    return MODEL_IDS.get(name) if name else None


def build_catalog_index(catalog_dir=CATALOG_DIR):
    index = {}
    if not Path(catalog_dir).is_dir():
        return index
    for entry in sorted(Path(catalog_dir).iterdir()):
        if not entry.is_dir():
            continue
        listing_path = entry / "LISTING.md"
        if not listing_path.is_file():
            continue
        text = listing_path.read_text(encoding="utf-8")
        title = listing_title(text)
        if not title:
            continue
        index[title] = {
            "dir_name": entry.name,
            "dir_path": str(entry),
            "listing_path": str(listing_path),
            "pricing": parse_listing_pricing(text),
            "caps": parse_listing_caps(text),
            "model_id": parse_listing_model_id(text),
            "has_update": (entry / "UPDATE.json").is_file(),
            "price_down_done": (entry / PRICE_DOWN_DONE_FILENAME).is_file(),
        }
    return index


# ---------------------------------------------------------------------------
# Traffic views per agent (from the hourly reconcile's traffic_sources.by_agent).
# ---------------------------------------------------------------------------

def views_by_agent(hourly_reconcile):
    out = {}
    by_agent = (((hourly_reconcile or {}).get("traffic_sources") or {}).get("by_agent")) or {}
    for agent_id, windows in by_agent.items():
        totals = (((windows or {}).get("last_30d") or {}).get("totals")) or {}
        views = totals.get("views")
        if isinstance(views, (int, float)) and not isinstance(views, bool):
            out[str(agent_id)] = views
    return out


# ---------------------------------------------------------------------------
# Lineage (rule 5 / Task C3): a catalog entry is a clone of another when its
# directory name is the parent's directory name with a niche prefix, e.g.
# "ad-hook-lab" / "reels-hook-lab" are clones of "hook-lab" -- the naming
# convention already used for every Hook Lab derivative in skills/capafy/catalog.
# ---------------------------------------------------------------------------

def catalog_children_titles(catalog_by_title, parent_dir_name):
    if not parent_dir_name:
        return []
    suffix = "-" + parent_dir_name
    return [
        title for title, info in (catalog_by_title or {}).items()
        if (info or {}).get("dir_name") not in (None, parent_dir_name)
        and str(info.get("dir_name")).endswith(suffix)
    ]


# ---------------------------------------------------------------------------
# Rule 6 price-down math (Dais 2026-10-08 override): a non-seller's price may
# drop, once, to the successful-seller band's bottom (p25) -- but never below
# the Sonnet 5/5.5 cost floor, and never above the Agent's current price.
# ---------------------------------------------------------------------------

def round_up_to_x99(value):
    """Smallest N.99 price >= value (Capafy list prices are always N.99)."""
    import math
    if value is None or value <= 0:
        return 0.99
    whole = math.ceil(value - 0.99 - 1e-9)
    if whole < 0:
        whole = 0
    return round(whole + 0.99, 2)


def cost_floor_price(cap_requests):
    """Smallest x.99 list price whose net-of-Capafy's-20%-fee revenue still
    covers cap_requests x Sonnet 5/5.5 cost x the safety margin."""
    floor_cost = (cap_requests or 0) * COST_PER_REQUEST_USD_SONNET5 * COST_FLOOR_SAFETY_MARGIN
    floor_price_raw = floor_cost / (1 - CAPAFY_FEE_RATE)
    return round_up_to_x99(floor_price_raw)


def compute_price_down(current_price, band, cap_requests):
    """New, strictly-lower price for one pricing cycle, or None if there is no
    valid lower price (missing band data, or the cost floor already meets or
    exceeds the current price). Never returns a price >= current_price."""
    if current_price is None or not band:
        return None
    band_p25 = band.get("p25")
    if band_p25 is None:
        return None
    floor_price = cost_floor_price(cap_requests)
    new_price = max(band_p25, floor_price)
    if new_price >= current_price:
        return None
    return new_price


def rewrite_listing_prices(text, new_prices):
    """Rewrite only the price cell of each cycle in new_prices in the Pricing
    table, keeping cap/trial columns and every other line untouched -- the
    same one-column edit a human has always made by hand before a reprice."""
    if not new_prices:
        return text
    pattern = re.compile(r"^(\|\s*)(day|week|month|year|download)(\s*\|\s*)\$?[\d.]+(\s*\|.*)$", re.M)

    def repl(match):
        cycle = match.group(2)
        if cycle not in new_prices:
            return match.group(0)
        return f"{match.group(1)}{cycle}{match.group(3)}${new_prices[cycle]:.2f}{match.group(4)}"

    return pattern.sub(repl, text)


def apply_not_selling_price_down(catalog_dir, listing_path, update, new_prices):
    """Side effect for the not_selling_price_down finding: rewrite LISTING.md's
    Pricing table to the new (lower) prices, queue the UPDATE.json the factory
    already reads, and drop a PRICE_DOWN_DONE.json marker so this Agent is never
    auto-repriced down a second time. No-ops if UPDATE.json already exists
    (queue_update_file's own guard) -- then nothing is written at all."""
    if not queue_update_file(catalog_dir, update):
        return False
    listing_path = Path(listing_path)
    listing_path.write_text(rewrite_listing_prices(listing_path.read_text(encoding="utf-8"), new_prices),
                             encoding="utf-8")
    observed_at = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
    marker = {"agent_id": update.get("agent_id"), "new_prices": new_prices, "observed_at": observed_at}
    (Path(catalog_dir) / PRICE_DOWN_DONE_FILENAME).write_text(
        json.dumps(marker, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return True


# ---------------------------------------------------------------------------
# Decision engine (pure, fixture-testable).
# ---------------------------------------------------------------------------

def decide_actions(analytics_rows, server_by_id, catalog_by_title, price_bands, views, frozen_ids=None):
    """One decision dict per skill in analytics_rows. Never mutates input."""
    bands = (price_bands or {}).get("bands") or {}
    rows_by_name = {r.get("name"): r for r in (analytics_rows or [])}
    decisions = []
    for row in analytics_rows or []:
        agent_id = str(row.get("agent_id") or "")
        name = row.get("name") or ""
        server = server_by_id.get(agent_id)
        catalog = catalog_by_title.get(name)
        pending = bool(server) and server.get("agentStatus") in PENDING_SERVER_STATUSES
        has_update_file = bool(catalog and catalog.get("has_update"))
        blocked = pending or has_update_file
        block_reason = "pending_review" if pending else ("update_already_queued" if has_update_file else None)

        net = _num(row.get("net_revenue_30d_usd"))
        cost = _num(row.get("cost_30d_actual_usd"))
        if cost is None:
            cost = _num(row.get("cost_30d_usd"))
        orders = _num(row.get("stats_30d_orders")) or 0.0
        model = str(row.get("model") or "")
        agent_views = views.get(agent_id)

        decision = {
            "agent_id": agent_id, "name": name, "model": model,
            "net_revenue_30d_usd": net, "cost_30d_actual_usd": cost,
            "stats_30d_orders": orders, "views_30d": agent_views,
            "findings": [],
        }
        if agent_id in (frozen_ids or set()):
            # Dais 2026-10-07: a frozen Agent gets no automated change of any kind.
            decision["findings"].append({"rule": "frozen", "action": "skip", "reason": "dais_frozen"})
            decisions.append(decision)
            continue

        # 1. Losing money.
        losing = cost is not None and cost > 0 and (
            (net is not None and net > 0 and cost > LOSING_MONEY_COST_RATIO * net)
            or (net is not None and net <= 0)
        )
        if losing:
            if blocked:
                decision["findings"].append({"rule": "losing_money", "action": "skip", "reason": block_reason})
            elif not catalog:
                decision["findings"].append({"rule": "losing_money", "action": "skip", "reason": "no_catalog_match"})
            elif not server:
                decision["findings"].append({"rule": "losing_money", "action": "skip", "reason": "no_server_match"})
            elif CHEAP_MODEL_NAME_TOKEN in model.lower():
                decision["findings"].append({
                    "rule": "losing_money", "action": "manual_review",
                    "reason": "already_on_cheap_model_needs_price_or_scope_fix",
                })
            else:
                decision["findings"].append({
                    "rule": "losing_money", "action": "report_only",  # Dais 2026-10-07: never change a published Agent automatically
                    "update": {
                        "agent_id": agent_id,
                        "from_version_id": str(server.get("latestAgentVersionId") or ""),
                        "target_model_id": TARGET_CHEAP_MODEL_ID,
                        "reason": "daily_decision_losing_money_switch_to_cheap_model",
                    },
                    "catalog_dir": catalog["dir_path"],
                })

        # 2. Underpriced vs. the successful-seller band.
        if catalog:
            pricing = catalog.get("pricing") or {}
            download_price = pricing.get("download")
            download_band = bands.get("download")
            if download_price is not None and download_band and download_price < download_band["p25"] - UNDERPRICE_MARGIN_USD:
                already_has_action = any(f.get("action") == "queue_update" for f in decision["findings"])
                # Dais 2026-10-06: never reprice an Agent that is already selling at a profit.
                profitable = orders > 0 and net is not None and net > 0 and not losing
                if profitable and not blocked and not already_has_action:
                    decision["findings"].append({
                        "rule": "underpriced", "action": "skip", "reason": "profitable_seller_frozen",
                    })
                elif blocked or already_has_action:
                    decision["findings"].append({
                        "rule": "underpriced", "action": "skip",
                        "reason": block_reason or "losing_money_update_already_queued",
                    })
                elif not server:
                    decision["findings"].append({"rule": "underpriced", "action": "skip", "reason": "no_server_match"})
                else:
                    decision["findings"].append({
                        "rule": "underpriced", "action": "report_only",  # Dais 2026-10-07: never change a published Agent automatically
                        "update": {
                            "agent_id": agent_id,
                            "from_version_id": str(server.get("latestAgentVersionId") or ""),
                            "target_one_time_fee": f"{download_band['median']:.2f}",
                            "reason": "daily_decision_reprice_to_successful_seller_band",
                        },
                        "catalog_dir": catalog["dir_path"],
                    })
            for cycle in ("day", "week", "month", "year"):
                price = pricing.get(cycle)
                band = bands.get(cycle)
                if price is not None and band and price < band["p25"] - UNDERPRICE_MARGIN_USD:
                    decision["findings"].append({
                        "rule": "underpriced", "action": "blocked_no_cp1_support",
                        "cycle": cycle, "our_price": price, "band_p25": band["p25"],
                        "reason": "cp1_has_no_subscription_cycle_reprice_field_yet",
                    })

        # 3. Zero sales with real traffic.
        if orders == 0 and isinstance(agent_views, (int, float)) and agent_views >= ZERO_SALES_VIEWS_THRESHOLD:
            decision["findings"].append({
                "rule": "zero_sales_with_views", "action": "retire_or_rewrite_candidate",
                "views_30d": agent_views,
            })

        # 5. Winner cloning (Task C3): a parent with real traction (>=3 30d
        # orders) gets at most one clone opportunity a day, unless 2+ of its
        # already-live derivatives (matched via the catalog dir-name
        # lineage) are already selling worse than it -- then stop cloning
        # that family instead (regulatory 4.2 mass-upload ban).
        # Paid traction only: free downloads (e.g. Japanese Humanizer before its
        # 2026-09-29 price fix: 5 orders, $0) are not a winner to clone.
        if catalog and orders >= WINNER_CLONE_MIN_ORDERS and (net or 0) > 0:
            children_titles = catalog_children_titles(catalog_by_title, catalog.get("dir_name"))
            underperforming = []
            for child_title in children_titles:
                child_row = rows_by_name.get(child_title)
                if child_row is None:
                    continue  # not live yet -- no measured data to judge it by
                child_orders = _num(child_row.get("stats_30d_orders")) or 0.0
                if child_orders < orders:
                    underperforming.append(child_title)
            if len(underperforming) >= WINNER_CLONE_STOP_CHILD_COUNT:
                decision["findings"].append({
                    "rule": "winner_clone", "action": "stop", "parent": name,
                    "reason": "children_underperform", "children": underperforming,
                })
            else:
                decision["findings"].append({
                    "rule": "winner_clone", "action": "queue_opportunity",
                    "opportunity": {
                        "kind": "winner_clone", "parent_agent_id": agent_id, "parent_title": name,
                        "tag": f"winner_clone_{agent_id}", "requirement": WINNER_CLONE_REQUIREMENT,
                    },
                })

        decisions.append(decision)
    return decisions


def build_telegram_summary(decisions, opportunity, observed_at):
    """One-screen Japanese summary, numbers-first (per SSOT C6: '日次レポートの数字 → 次の行動の記録')."""
    queued = [d for f in [dec["findings"] for dec in decisions] for d in f if d.get("action") == "queue_update"]
    retire = [dec for dec in decisions if any(f.get("action") == "retire_or_rewrite_candidate" for f in dec["findings"])]
    manual = [dec for dec in decisions if any(f.get("action") == "manual_review" for f in dec["findings"])]
    lines = [f"Capafy 日次分析 {observed_at}"]
    lines.append(f"分析対象 {len(decisions)} スキル / 新規キュー {len(queued)} 件"
                 f" / 要手動確認 {len(manual)} 件 / 撤退・書き直し候補 {len(retire)} 件")
    for dec in decisions:
        for finding in dec["findings"]:
            if finding.get("action") == "queue_update":
                update = finding["update"]
                target = update.get("target_model_id") or f"${update.get('target_one_time_fee')}"
                lines.append(f"・{dec['name']}: {finding['rule']} → {target} を queue（{update['reason']}）")
    for dec in retire[:5]:
        lines.append(f"・{dec['name']}: 30日売上0・閲覧{dec['views_30d']} → 書き直し/取り下げ候補")
    if opportunity:
        lines.append(f"次カテゴリ候補: {opportunity['tag']}（売れ筋例 {opportunity['example_title']}"
                      f"・売上台数 {opportunity['example_sales']:.0f}）")
    return "\n".join(lines)


def rank_shelves(market_winners, own_rows):
    """Rank categories ("shelves") by where the market is biggest and we're thinnest.
    market_sold_total = sum(sold) of market winners in that category; our_listings =
    count of our own rows in that category; our_sales_30d = sum(stats_30d_orders);
    score = market_sold_total / (1 + our_listings), sorted desc. Pure, fixture-testable
    like decide_actions -- own_rows must already carry a "category" key (see main() for
    how it's joined in from server agent data)."""
    market_sold_total: dict = {}
    for winner in market_winners or []:
        cat = winner.get("category")
        market_sold_total[cat] = market_sold_total.get(cat, 0.0) + (_num(winner.get("sold")) or 0.0)

    our_listings: dict = {}
    our_sales_30d: dict = {}
    for row in own_rows or []:
        cat = row.get("category")
        our_listings[cat] = our_listings.get(cat, 0) + 1
        our_sales_30d[cat] = our_sales_30d.get(cat, 0.0) + (_num(row.get("stats_30d_orders")) or 0.0)

    categories = set(market_sold_total) | set(our_listings)
    shelves = []
    for cat in categories:
        sold_total = market_sold_total.get(cat, 0.0)
        listings = our_listings.get(cat, 0)
        shelves.append({
            "category": cat,
            "category_name": CATEGORY_NAMES.get(int(_num(cat) or 0), "unknown") if cat is not None else "unknown",
            "market_sold_total": sold_total,
            "our_listings": listings,
            "our_sales_30d": our_sales_30d.get(cat, 0.0),
            "score": sold_total / (1 + listings),
        })
    shelves.sort(key=lambda s: s["score"], reverse=True)
    return shelves


# ---------------------------------------------------------------------------
# Side effects: queue files, write the dated decision record.
# ---------------------------------------------------------------------------

def queue_update_file(catalog_dir, update):
    path = Path(catalog_dir) / "UPDATE.json"
    if path.exists():
        return False
    path.write_text(json.dumps(update, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return True


def append_opportunity(path, opportunity, observed_at):
    """Dedup by tag; keeps the freshest observation per opportunity."""
    data = _load_json(path, {"schema_version": 1, "items": []})
    if not isinstance(data.get("items"), list):
        data["items"] = []
    if opportunity is None:
        return data
    items = [item for item in data["items"] if item.get("tag") != opportunity["tag"]]
    items.append({**opportunity, "observed_at": observed_at})
    data["items"] = items
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return data


def write_decision_record(decisions, opportunity, observed_at, telegram_summary, path_dir=DECISIONS_DIR):
    record = {
        "schema_version": 1,
        "kind": "capafy_daily_decision",
        "observed_at": observed_at,
        "decisions": decisions,
        "category_opportunity": opportunity,
        "telegram_summary": telegram_summary,
    }
    Path(path_dir).mkdir(parents=True, exist_ok=True)
    out_path = Path(path_dir) / f"{observed_at[:10]}.json"
    out_path.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return out_path


def main():
    observed_at = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
    analytics = _load_json(ANALYTICS_PATH, {}) or {}
    analytics_rows = analytics.get("per_skill_rows") or []
    hourly = _load_json(HOURLY_RECONCILE_PATH, {}) or {}
    price_bands = _load_json(PRICE_BANDS_PATH, {}) or {}
    catalog_by_title = build_catalog_index()
    views = views_by_agent(hourly)

    try:
        server_agents = fetch_server_agents()
    except Exception as e:
        print(f"[capafy_daily_decision] server fetch failed: {e}", file=sys.stderr)
        server_agents = []
    server_by_id = index_server_agents(server_agents)

    # (4) best uncovered category, from the latest dated market sweep if present.
    opportunity = None
    market_agents_files = sorted(STATE_HOME.glob("state/capafy-market-agents-*.json"))
    if market_agents_files:
        try:
            from capafy_market_sweep import top_uncovered_categories
        except ImportError:
            sys.path.insert(0, str(Path(__file__).resolve().parent))
            from capafy_market_sweep import top_uncovered_categories
        market_agents = _load_json(market_agents_files[-1], []) or []
        covered_tokens = list(catalog_by_title.keys())
        for title in catalog_by_title:
            covered_tokens.extend(title.lower().split())
        ranked = top_uncovered_categories(market_agents, covered_tokens)
        opportunity = ranked[0] if ranked else None

    try:
        frozen_ids = {str(a) for a in json.loads((REPO_ROOT / "skills/capafy/FROZEN.json").read_text()).get("agent_ids") or []}
    except (OSError, ValueError):
        frozen_ids = set()
    decisions = decide_actions(analytics_rows, server_by_id, catalog_by_title, price_bands, views, frozen_ids=frozen_ids)

    queued = 0
    for dec in decisions:
        for finding in dec["findings"]:
            if finding.get("action") == "queue_update":
                if queue_update_file(finding["catalog_dir"], finding["update"]):
                    queued += 1
            elif finding.get("action") == "queue_opportunity":
                # Rule 5 (C3): write the clone opportunity for the offline-build
                # prompt to pick up. The model-judged duplicate_gate still
                # decides before anything is submitted -- this never bypasses it.
                append_opportunity(OPPORTUNITIES_PATH, finding["opportunity"], observed_at)

    if opportunity:
        append_opportunity(OPPORTUNITIES_PATH, opportunity, observed_at)

    # (C2) best under-served shelf: category where the market sells big and we're thin.
    # Own rows need a category; analytics per_skill_rows has none, so join it in from the
    # matching server agent's categoryId (the same server_by_id already built above for
    # decide_actions) -- the one place own listings' category is actually available.
    market_winners = (_load_json(MARKET_WINNERS_PATH, {}) or {}).get("items") or []
    if market_winners:
        own_rows = [
            {**row, "category": (server_by_id.get(str(row.get("agent_id") or "")) or {}).get("categoryId")}
            for row in analytics_rows
        ]
        shelves = rank_shelves(market_winners, own_rows)
        if shelves:
            top_shelf = shelves[0]
            append_opportunity(
                OPPORTUNITIES_PATH,
                {"tag": f"shelf_category_{top_shelf['category']}", "kind": "market_shelf", **top_shelf},
                observed_at,
            )

    summary = build_telegram_summary(decisions, opportunity, observed_at)
    # pass path_dir explicitly: a bare DECISIONS_DIR default arg binds at def-time, so a
    # test monkeypatching the module-level DECISIONS_DIR would silently miss it and write
    # to the real state dir instead (caught while adding the C2 wiring test below).
    record_path = write_decision_record(decisions, opportunity, observed_at, summary, path_dir=DECISIONS_DIR)
    print(json.dumps({"ok": True, "decisions": len(decisions), "queued_updates": queued,
                       "record_path": str(record_path), "telegram_summary": summary}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
