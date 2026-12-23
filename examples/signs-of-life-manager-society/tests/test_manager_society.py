from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from manager_policy import ManagerMind, town_dukkha
from minds import FreeMind
from town import Settings, Town


def test_manager_mind_stays_quiet_against_theft_and_learns_online():
    mind = ManagerMind()
    town = Town(seed=42, settings=Settings(), mind=mind)
    p = town.living()[0]
    p.food = 0.08
    p.grain = 0
    p.coins = 0
    p.traits["generosity"] = 0.05
    p.traits["temper"] = 0.95
    town.granary = 10

    steal_delta, _ = mind.predict_dukkha_delta(town, p, {"kind": "steal", "who": town.living()[1].id})
    quiet_delta, _ = mind.predict_dukkha_delta(town, p, {"kind": "granary", "manager_mode": "stay_quiet"})
    assert steal_delta > quiet_delta

    for _ in range(120):
        town.step()
    assert mind.pred_updates > 0
    v = town.vitals()
    assert "dukkha_index" in v
    assert "manager_pred_rmse" in v
    assert v["dukkha_index"] >= 0.0


def test_manager_mind_releases_surplus_to_hungry_neighbor():
    mind = ManagerMind()
    town = Town(seed=7, settings=Settings(), mind=mind)
    donor, hungry = town.living()[0], town.living()[1]
    donor.grain = 12
    donor.food = 0.9
    hungry.grain = 0
    hungry.food = 0.15
    hungry.x, hungry.y = town.spot("square", hungry)
    plan = mind.decide(town, donor)
    assert plan["kind"] == "give"
    assert plan["who"] == hungry.id
    assert mind.release_share_count >= 1


def test_manager_vs_free_control_reproducible():
    t1 = Town(seed=42, settings=Settings(), mind=ManagerMind())
    t2 = Town(seed=42, settings=Settings(), mind=ManagerMind())
    for _ in range(240):
        v1 = t1.step()
        v2 = t2.step()
    assert v1 == v2

    t_free = Town(seed=42, settings=Settings(), mind=FreeMind())
    for _ in range(240):
        t_free.step()
    assert town_dukkha(t_free) >= 0.0
