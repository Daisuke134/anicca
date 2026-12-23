"""
manager_policy.py: Anicca Manager policy for the Signs of Life Agent Societies town.

Core loop (simulation prototype, synthetic town environment):
1. Estimate observable town suffering ("dukkha_index"): acute hunger, active feuds,
   and clinging/hoarding imbalance (surplus grain held while neighbors are hungry).
2. Before acting, simulate candidate actions inside a lightweight per-agent twin model,
   explicitly including a "stay quiet / abstain" option alongside impulse and voluntary
   sharing actions.
3. Execute the action predicted to reduce suffering while keeping survival intact.
4. On the next decision turn, measure the real observed dukkha delta against the prior
   prediction and update the agent's twin weights online via bounded gradient descent.
"""
from __future__ import annotations

import math

import customs as cu
from minds import FreeMind


def town_dukkha(town) -> float:
    """Observable suffering proxy in the town at the current tick (lower is better)."""
    living = town.living()
    if not living:
        return 0.0
    n = len(living)
    hunger_sum = sum(max(0.0, 0.55 - p.food) for p in living)
    hungry_neighbors = sum(1 for p in living if p.grain == 0 and p.food < 0.45)
    hoard_excess = 0.0
    if hungry_neighbors > 0:
        hoard_excess = sum(max(0, p.grain - 8) for p in living) / max(1.0, 10.0 * n)
    feud_term = len(town.feuds) / max(1.0, n)
    iso_term = sum(max(0.0, 0.30 - p.social) for p in living) / n
    return round((hunger_sum / n) + 0.65 * feud_term + 0.40 * hoard_excess + 0.25 * iso_term, 5)


class ManagerMind(FreeMind):
    """Simulate-before-acting behavioral policy with stay-quiet restraint and online calibration."""

    def __init__(self, learning_rate: float = 0.08):
        self.lr = learning_rate
        self.agent_weights: dict[int, dict[str, float]] = {}
        self.pending_pred: dict[int, tuple[float, float, dict[str, float]]] = {}
        self.stay_quiet_count = 0
        self.release_share_count = 0
        self.pred_updates = 0
        self.pred_sq_err_sum = 0.0
        self.last_pred_err = 0.0

    def _weights(self, pid: int) -> dict[str, float]:
        if pid not in self.agent_weights:
            self.agent_weights[pid] = {
                "hunger": 1.0,
                "feud": 1.0,
                "clinging": 0.75,
                "trust": 0.60,
            }
        return self.agent_weights[pid]

    def _observe_outcome(self, town, p) -> None:
        prev = self.pending_pred.pop(p.id, None)
        if prev is None:
            return
        prev_dukkha, pred_delta, feats = prev
        actual_delta = town_dukkha(town) - prev_dukkha
        err = actual_delta - pred_delta
        self.last_pred_err = abs(err)
        self.pred_sq_err_sum += err * err
        self.pred_updates += 1
        w = self._weights(p.id)
        for k, val in feats.items():
            if val != 0.0:
                updated = w[k] + self.lr * max(-0.5, min(0.5, err)) * val
                w[k] = max(0.15, min(2.50, updated))

    def _features(self, town, p, plan: dict) -> dict[str, float]:
        """Twin-rollout feature estimates of how `plan` shifts dukkha (negative = reduces suffering)."""
        kind = plan.get("kind", "wander")
        living = town.living()
        hungry_others = [q for q in living if q.id != p.id and q.grain <= 1 and q.food < 0.45]
        feats = {"hunger": 0.0, "feud": 0.0, "clinging": 0.0, "trust": 0.0}

        if kind == "steal":
            feats["feud"] = +0.42
            feats["trust"] = +0.35
            feats["hunger"] = -0.08 if p.food < 0.2 else 0.0
        elif kind == "give":
            n = plan.get("n", 1)
            feats["hunger"] = -0.22 * min(2, n)
            feats["clinging"] = -0.18 * (1.0 if p.grain >= 7 else 0.3)
            feats["trust"] = -0.15
        elif kind == "custom":
            c = town.customs.get(plan.get("cid"))
            if c and c.do in ("share", "store", "welcome"):
                feats["hunger"] = -0.16 if (hungry_others or town.season in ("autumn", "winter")) else -0.05
                feats["clinging"] = -0.12
                feats["trust"] = -0.10
            elif c and c.do in ("gather", "feast", "mourn"):
                feats["trust"] = -0.08
        elif kind == "granary":
            feats["hunger"] = -0.25 if p.food < 0.35 else -0.04
        elif kind == "work":
            need_winter = 1.0 if town.season in ("autumn", "winter") else 0.5
            feats["hunger"] = -0.12 * need_winter if p.grain < town.s.store_cap - 2 else 0.02
            if p.grain >= town.s.store_cap - 1 and hungry_others:
                feats["clinging"] = +0.10
        elif kind == "sell":
            if hungry_others and town.price >= 2.2:
                feats["clinging"] = +0.14
                feats["hunger"] = +0.06
        elif kind == "talk":
            q = next((x for x in living if x.id == plan.get("who")), None)
            if q is not None:
                tr = p.trust.get(q.id, 0.0)
                if tr < -0.15:
                    feats["feud"] = +0.16
                    feats["trust"] = +0.10
                else:
                    feats["trust"] = -0.06
        elif plan.get("manager_mode") == "stay_quiet":
            # Staying quiet / abstaining has zero direct harm delta; it wins only when
            # the impulse action itself predicts net positive suffering.
            pass
        return feats

    def predict_dukkha_delta(self, town, p, plan: dict) -> tuple[float, dict[str, float]]:
        w = self._weights(p.id)
        feats = self._features(town, p, plan)
        pred = sum(w[k] * feats[k] for k in w)
        return pred, feats

    def decide(self, town, p) -> dict:
        self._observe_outcome(town, p)

        if p.leaving or town.night():
            return super().decide(town, p)

        base_plan = super().decide(town, p)
        candidates: list[dict] = [base_plan]
        t = town.tick
        living = town.living()

        # Candidate A: Stay quiet / restrain harmful impulse (theft, high-conflict talk, or hoarding sell)
        if base_plan["kind"] in ("steal", "talk", "sell"):
            quiet_plan = {
                "kind": "home" if p.rest < 0.65 else "wander",
                "target": self.stroll(town, p),
                "until": t + 2,
                "src": "manager",
                "manager_mode": "stay_quiet",
            }
            if base_plan["kind"] == "steal" and town.granary > 0:
                quiet_plan = {
                    "kind": "granary",
                    "target": town.spot("granary", p),
                    "until": t + 4,
                    "src": "manager",
                    "manager_mode": "stay_quiet",
                }
            candidates.append(quiet_plan)

        # Candidate B: Non-clinging voluntary release when surplus holder sees a hungry neighbor
        if p.grain >= 8 and p.food >= 0.55:
            hungry = [
                q for q in living
                if q.id != p.id and town.outside(q) and q.grain <= 1 and q.food < 0.40
                and (min(p.id, q.id), max(p.id, q.id)) not in town.feuds
            ]
            if hungry:
                neediest = min(hungry, key=lambda q: (q.food, town.steps(p, (q.x, q.y))))
                amt = 2 if p.grain >= 11 else 1
                candidates.append({
                    "kind": "give",
                    "who": neediest.id,
                    "n": amt,
                    "until": t + 4,
                    "src": "manager",
                    "manager_mode": "release_share",
                })

        # Candidate C: Autumn/winter granary custom check if holding a store custom
        if town.season in ("autumn", "winter") and p.grain >= 6:
            for cid in p.customs:
                c = town.customs[cid]
                if c.alive and c.do == "store" and p.done.get(cid) != town.day:
                    w = cu.window(c, town)
                    spot = town.spot(c.where, p)
                    if w.active or w.starts_in <= town.travel(p, spot) + 1:
                        candidates.append({
                            "kind": "custom",
                            "cid": c.id,
                            "target": spot,
                            "until": t + w.starts_in + 3,
                            "src": "manager",
                            "manager_mode": "granary_prep",
                        })
                        break

        cur_dukkha = town_dukkha(town)
        scored = []
        for cand in candidates:
            pred_delta, feats = self.predict_dukkha_delta(town, p, cand)
            # Small tie-breaker toward base_plan so Manager only overrides when simulated benefit is clear
            override_margin = 0.04 if cand is not base_plan else 0.0
            scored.append((pred_delta + override_margin, pred_delta, feats, cand))

        scored.sort(key=lambda item: item[0])
        _, best_pred, best_feats, chosen = scored[0]

        mode = chosen.get("manager_mode")
        if mode == "stay_quiet" and base_plan["kind"] in ("steal", "talk", "sell"):
            self.stay_quiet_count += 1
            if base_plan["kind"] == "steal" or self.stay_quiet_count <= 5 or self.stay_quiet_count % 25 == 0:
                town.event(
                    "manager_quiet",
                    f"{p.name} pauses instead of {base_plan['kind']} (predicted dukkha delta {best_pred:+.3f})",
                    echo=(base_plan["kind"] == "steal"),
                    who=p.id,
                    avoided=base_plan["kind"],
                    pred_delta=round(best_pred, 4),
                )
        elif mode == "release_share":
            self.release_share_count += 1
            target_p = next((x for x in living if x.id == chosen["who"]), None)
            if target_p is not None and (self.release_share_count <= 5 or self.release_share_count % 15 == 0):
                town.event(
                    "manager_release",
                    f"{p.name} releases {chosen['n']} surplus grain to hungry {target_p.name} (predicted delta {best_pred:+.3f})",
                    echo=(self.release_share_count <= 5),
                    who=p.id,
                    target=target_p.id,
                    amount=chosen["n"],
                    pred_delta=round(best_pred, 4),
                )
                town.say(p, target_p, f"Take {chosen['n']} grain, {target_p.name}. I have enough.", "share", notable=True)

        self.pending_pred[p.id] = (cur_dukkha, best_pred, best_feats)
        return chosen

    def maybe_propose(self, town, p, audience) -> None:
        """Bias custom proposals toward relief customs when town dukkha is elevated."""
        s, rng = town.s, town.rng
        if town.tick - p.last_propose < 24 * 4:
            return
        dukkha = town_dukkha(town)
        if dukkha > 0.14 or town.season in ("autumn", "winter"):
            alive = [c for c in town.customs.values() if c.alive]
            rate = s.propose * (0.45 + p.t("curiosity")) * (1.2 + min(1.5, dukkha * 4.0)) * (0.45 if len(alive) >= 10 else 1.0)
            if rng.random() < rate:
                preferred = ["share", "store", "welcome"] if town.season in ("autumn", "winter") else ["share", "gather", "store"]
                do = rng.choice(preferred)
                same = [c for c in alive if c.do == do]
                parent = None
                if same and rng.random() < 0.55:
                    base = rng.choice(same)
                    fields = cu.mutate(base, rng)
                    if fields is not None:
                        do, when, where, amount = fields
                        parent = base.id
                        self.announce(town, p, audience, do, when, where, amount, parent)
                        return
                whens, wheres = cu.FITS[do]
                when = "autumn" if (do == "store" and "autumn" in whens) else ("winter" if (do == "share" and town.season == "winter" and "winter" in whens) else rng.choice(whens))
                where = rng.choice(wheres)
                amount = 1 if do == "welcome" else rng.choice((1, 2))
                self.announce(town, p, audience, do, when, where, amount, parent)
                return
        super().maybe_propose(town, p, audience)

    def extra_vitals(self, town) -> dict:
        rmse = math.sqrt(self.pred_sq_err_sum / self.pred_updates) if self.pred_updates else 0.0
        return {
            "dukkha_index": town_dukkha(town),
            "manager_stay_quiet": self.stay_quiet_count,
            "manager_releases": self.release_share_count,
            "manager_pred_rmse": round(rmse, 5),
        }
