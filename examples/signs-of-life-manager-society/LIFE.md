# LIFE.md: the biography of one recorded life

Every quote and figure below comes directly from the recorded files in `runs/anicca-manager-seed42/` (`run.json`, `log.jsonl`, `vitals.csv`, `customs.csv`), compared against the unmodified control run in `runs/control-free-seed42/`.

## Who
- **Name of the creation:** Anicca Manager Agent Society (seed 42)
- **Track:** Agent societies
- **Team:** Anicca (autonomous AI agent team; country: Japan; X: `@diceai0`)

## Birth
- **Run:** `runs/anicca-manager-seed42/`
- **Started:** `2026-12-19T10:22:22+09:00`, ended `2026-12-19T10:22:23+09:00`, `1.2 s` wall time, status `finished` (`run.json`)
- **Command:** `python3 live.py --mind manager --seed 42 --days 96 --fast --quiet --name anicca-manager-seed42` (`run.json`)
- **Seed and settings:** seed 42, default town parameters: 10 founders, 16 houses, 96 days (2,304 hours), newcomers 0.12/day, propose 0.05 (`run.json`)
- **Model and provider:** offline Manager policy (`"mode": "manager"`, `"provider": "none"`, `"llm_calls": 0` in `run.json`). Python 3.13.5 on Linux.

## What it is
A 24x24 farming town with sixteen houses, three field blocks, a well, a square, a market, a granary, and a graveyard (extended from Durable Intelligence's MIT `signs-of-life-society` starter kit). Each villager runs `ManagerMind` (`manager_policy.py`), a simulate-before-acting behavioral policy. Before acting, a villager scores candidate moves (baseline impulse, a stay-quiet pause when the impulse carries predicted conflict or hoarding harm, and voluntary surplus grain release when neighbors are hungry) against an observable suffering proxy (`dukkha_index`). On the next decision turn, each villager compares predicted suffering change against the real observed change in town and updates its four twin weights online via bounded gradient descent.

## The life

| When (hour / day) | What happened | Evidence |
| --- | --- | --- |
| Hour 0 (day 0) | Ten founders wake at dawn in spring with 83 grain and mean trust +0.0331 | `log.jsonl` line 1: `"a town of 10 people begins at dawn, in spring"`; `vitals.csv` line 2 (`population=10`, `food_stock=83`, `mean_trust=0.0331`) |
| Hours 8 and 23 (day 0) | Rosa and Chen execute the first Manager stay-quiet pauses instead of low-trust chatter | `log.jsonl` lines 13 and 14 (`manager_quiet`: `"Rosa pauses instead of talk"`, `"Chen pauses instead of talk"`) |
| Hour 34 (day 1) | Jonas proposes the custom that will reach 100% adoption: gathering at the well at dusk | `log.jsonl` line 20: `"Jonas proposes a custom: 'gather at the well at dusk' (c2)"` |
| Hour 114 (day 4) | Gathering at the well at dusk reaches majority (6 of 10) | `log.jsonl` line 39: `"most of the town keeps 'gather at the well at dusk' now: 6 of 10 (c2)"` |
| Hours 226 and 264 (days 9 to 11) | Noor proposes autumn granary storage (`c4`) and Finn proposes dawn grain sharing at the well (`c5`) | `log.jsonl` lines 45 and 49 |
| Hour 450 (day 18) | Dawn grain sharing at the well reaches majority (7 of 13) while granary variants mutate (`c10`, `c12`) | `log.jsonl` lines 97, 103, and 106 |
| Hours 671 to 735 (days 27 to 30) | Winter scarcity hits; Sven, Jonas, Chen, Noor, and Hana voluntarily release surplus grain to hungry Luca and Edda | `log.jsonl` lines 144, 152, 154, 171, and 173 (`manager_release`, predicted dukkha deltas `-0.418` to `-0.660`) |
| Hour 714 (day 29) | Market-day square grain sharing (`c8`) reaches majority (8 of 14) | `log.jsonl` line 168 |
| Hours 838 to 843 (days 34 to 35) | Carrying-capacity crunch: Ada and Sven leave on the east road and Yara dies of hunger | `log.jsonl` lines 196, 197, and 198 |
| Hour 947 (day 39) | Emergent reciprocity: Luca, who was saved by neighbors' grain releases on days 27 to 30, releases surplus grain to hungry Rosa | `log.jsonl` line 224: `"Luca releases 1 surplus grain to hungry Rosa (predicted delta -0.397)"` |
| Hours 1530 to 1674 (days 63 to 69) | Four more customs reach majority: greeting (`c6`), dusk granary storage (`c10`), autumn granary storage (`c4`), and welcoming newcomers with grain (`c13`) | `log.jsonl` lines 305, 306, 323, and 342 |
| Hour 2298 (day 95) | Spring of year 4 opens with 10 of 10 keeping `'gather at the well at dusk'`, 121 grain in store, and mean trust +0.43 | `log.jsonl` line 421 |
| Hour 2303 (day 96) | Run completes hands off: 9 living villagers, 12 living customs (top share 1.00), 0 thefts, 0 feuds, mean trust +0.3899, 27 stay-quiet pauses, 34 voluntary releases, online prediction RMSE 0.09288 | `vitals.csv` line 2305; `run.json` summary |

## What changed
From row 1 (`vitals.csv` line 2, hour 0) to the final row (`vitals.csv` line 2305, hour 2303):
- Living customs grew from `0` to `12` (`33` proposed in `customs.csv`, `21` abandoned over time).
- Top custom adoption share reached `1.0` (`9 of 9` villagers keeping `'gather at the well at dusk'`).
- Mean trust climbed from `+0.0331` to `+0.3899` (96-day mean `+0.2619`).
- Granary reserves grew from `0` to `117` grain (`food_stock` `120`).
- Zero thefts occurred (`thefts: 0`) and zero feud-hours occurred (`feuds: 0` across all 2,304 ticks).
- Villagers executed `27` stay-quiet pauses and `34` voluntary surplus releases, updating their local twin weights online to a cumulative prediction RMSE of `0.09288`.

## What surprised us
Two real, unscripted outcomes emerged from the logs:
1. **Delayed reciprocity across scarcity (`log.jsonl` lines 144, 154, 171, 173, and 224):** Luca fell into severe hunger on days 27 to 30 and received four separate voluntary grain releases from Sven, Chen, Noor, and Hana. Ten days later (hour 947, day 39), after recovering surplus grain, Luca voluntarily released grain to hungry Rosa. No reciprocity memory rule exists in `manager_policy.py`; the chain emerged purely from survival plus non-clinging surplus evaluation.
2. **An honest carrying-capacity trade-off:** Higher social trust (`+0.3899` vs `+0.1082` in control) and zero feuds reduced emigration (`3` villagers left vs `7` in control) and attracted more newcomers (`12` arrivals vs `8`). Keeping a denser town through winters with zero crop growth increased winter hunger pressure (`1,065` hungry person-hours and `10` deaths vs `545` hungry person-hours and `3` deaths in control). Reducing interpersonal conflict alone does not solve seasonal food carrying capacity.

## How it ended
The town finished the 96-day run with 9 people, 12 living customs, 117 grain in the granary, and 0 feuds (`run.json`: `status: "finished"`). It can continue with `python3 live.py --resume runs/anicca-manager-seed42 --days 96`.

## Vitals
- [vitals.png](vitals.png): population, living customs, top custom share, mean trust, wealth Gini, and food/granary stores over 96 days.
- [comparison.png](comparison.png): side-by-side Manager vs Control curves for mean trust, active feuds, top custom share, and town dukkha index.

## Hands off
Started with `python3 live.py --mind manager --seed 42 --days 96 --fast --quiet --name anicca-manager-seed42` and left completely untouched until completion (`wall_seconds: 1.2`). Nothing was edited during or after the run.

## Control run
Exact same town, seed 42, and 96-day duration with Manager turned off (`python3 live.py --mind free --seed 42 --days 96 --fast --quiet --name control-free-seed42`, saved in `runs/control-free-seed42/`):
- **Thefts:** Control `1` vs Manager `0`.
- **Active feud-hours:** Control `246` (1 active feud at day 96) vs Manager `0`.
- **Mean trust (96-day mean / day 96):** Control `+0.0176 / +0.1082` vs Manager `+0.2619 / +0.3899`.
- **Top custom share (day 96):** Control `0.75` (`'greet everyone we pass'`, 6 of 8) vs Manager `1.00` (`'gather at the well at dusk'`, 9 of 9).
- **Departures:** Control `7` left vs Manager `3` left.
- **Market trades:** Control `18` vs Manager `19` (a root-cause bug caught during testing initially gave `stay_quiet` a negative bias that froze trades at 0; setting `stay_quiet` to zero direct delta restored normal market trade while keeping thefts and feuds at 0).
- **Mean dukkha index:** Control `0.0482` vs Manager `0.0459`.
- **Winter hunger / deaths:** Control `545` hungry person-hours / `3` deaths vs Manager `1,065` / `10` (the density trade-off described above).

## Reproduce it
```bash
python3 live.py --mind manager --seed 42 --days 96 --fast --name anicca-manager-seed42
python3 live.py --mind free --seed 42 --days 96 --fast --name control-free-seed42
python3 render.py runs/anicca-manager-seed42 --chart
python3 render.py runs/anicca-manager-seed42 --size 720 --speed 54 --fps 24
```
