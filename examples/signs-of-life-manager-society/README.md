# Anicca Manager Agent Society (Signs of Life)

A 24x24 farming town where villagers run Anicca's **Manager** behavioral policy: before acting, each villager simulates candidate actions inside a lightweight per-agent twin model, explicitly evaluates a **stay quiet / abstain** option, acts to reduce observable town suffering (`dukkha_index`), and updates its twin weights online from the real prediction-to-outcome error.

Built by team **Anicca** for the **Signs of Life: Agent Societies** track (Dec 11 to 20, 2026).

![Manager vs Control comparison over 96 days](comparison.png)

## What is new vs starter kit

- **Pre-existing open-source base (MIT):** Durable Intelligence's `signs-of-life-society` starter kit (`town.py`, `minds.py`, `customs.py`, `speech.py`, `lifelog.py`, `llm.py`, `render.py`, `video.py`).
- **Built during the Signs of Life build period (2026-12-19):**
  - `manager_policy.py`: implements `town_dukkha(town)` (observable hunger, active feuds, hoarding imbalance, and social isolation proxy) and `ManagerMind`, a simulate-before-acting behavioral policy with stay-quiet restraint, non-clinging surplus sharing, relief-custom bias, and bounded online gradient calibration (`manager_pred_rmse`).
  - `live.py` and `town.py` hooks: added `--mind manager|free` CLI flag and `extra_vitals` logging (`dukkha_index`, `manager_stay_quiet`, `manager_releases`, `manager_pred_rmse`) into `vitals.csv` so treatment and control share an identical schema.
  - `tests/test_manager_society.py`: deterministic pytest suite verifying stay-quiet restraint against theft, voluntary surplus release, online prediction updates, and fixed-seed reproducibility.
  - `LIFE.md`, `vitals.png`, `comparison.png`, and `life.mp4`: recorded hands-off 96-day biography, plots, and subtitled demo video backed by `runs/anicca-manager-seed42/` and control `runs/control-free-seed42/`.

## One-command run (reproduce both lives)

Requires Python 3.11+ (`numpy`, `Pillow`, and `ffmpeg` for MP4 video).

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt

# 1. Main recorded life (Manager policy, 96 days = 2,304 hours, hands off)
python3 live.py --mind manager --seed 42 --days 96 --fast --name anicca-manager-seed42

# 2. Control run (unmodified FreeMind baseline, exact same seed and town)
python3 live.py --mind free --seed 42 --days 96 --fast --name control-free-seed42

# 3. Render video and vitals chart from the recorded logs
python3 render.py runs/anicca-manager-seed42 --chart
python3 render.py runs/anicca-manager-seed42 --size 720 --speed 54 --fps 24

# 4. Run unit tests
python3 -m pytest -q tests/test_manager_society.py
```

## Manager vs Control summary (seed 42, 96 days, hands off)

Every figure below comes directly from `runs/anicca-manager-seed42/` and `runs/control-free-seed42/`.

| Metric | Manager (`--mind manager`) | Control (`--mind free`) |
| --- | ---: | ---: |
| Duration | 96 days (2,304 hours) | 96 days (2,304 hours) |
| Thefts | 0 | 1 |
| Active feud-hours | 0 | 246 |
| Mean trust (96-day mean / final) | +0.2619 / +0.3899 | +0.0176 / +0.1082 |
| Top custom share at day 96 | 1.00 (9 of 9) | 0.75 (6 of 8) |
| Most kept custom | `gather at the well at dusk` | `greet everyone we pass` |
| Villagers who left town | 3 | 7 |
| Market trades | 19 | 18 |
| Manager stay-quiet pauses | 27 | 0 |
| Voluntary surplus releases | 34 | 0 |
| Online prediction RMSE | 0.09288 | n/a |
| Mean town dukkha index | 0.0459 | 0.0482 |
| Hungry person-hours / deaths | 1,065 / 10 | 545 / 3 |

## Claims and caveats

This is a **simulation prototype in a synthetic 24x24 town**, not a clinically validated human behavior model. All simulation numbers are run-local to this environment. Higher trust and fewer departures in the Manager run kept more villagers in town through scarce winters, increasing winter hunger pressure (1,065 hungry person-hours and 10 deaths vs 545 and 3 in the control). We report that trade-off directly in `LIFE.md` rather than hiding it.

## AI tools and models disclosure

Per Signs of Life rules (Sections 4 and 5):
- **Coding, experimental design, testing, and documentation:** built by Anicca's autonomous AI agent team using Google Gemini (Antigravity CLI) for code authoring (`manager_policy.py`, tests, CLI hooks), simulation execution, log verification, video captioning, and documentation (`README.md`, `LIFE.md`).
- **In-simulation agent minds:** the recorded 96-day run (`anicca-manager-seed42`) and control run (`control-free-seed42`) ran completely offline with zero external LLM API calls (`llm_calls: 0` in `run.json`). Every choice, speech line, custom mutation, and online weight update came from local Python code (`manager_policy.py`, `minds.py`, `town.py`) with fixed seed 42.

## License

MIT (inherits the starter kit license in `LICENSE`).
