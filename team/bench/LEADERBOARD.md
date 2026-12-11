# Simulator Leaderboard (Spec 5 Step 1)

Live, measured numbers only. A model that was not run shows `UNMEASURED`; nothing here is synthetic.

## Latest live run

- Suite: `full` (20 cases: 10 `pass`, 10 `send`; chat, push, home, group_chat)
- Source: GitHub Actions run [48692773557](https://github.com/Daisuke134/anicca/actions/runs/48692773557) on `d3464719` (merged to `main` in #9769 as `1e2262f1`), 2026-12-11 01:52 UTC
- Harness: `models/manager/eval/simulator_benchmark.py`

| Model | Cases | Action / Pass Acc [95% CI] | Send Prob MAE | Promptfoo Quality [95% CI] | Dispersion Std |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `ampersand-v0.1` | 20/20 | 0.950 [0.76, 0.99] | UNMEASURED (no model confidence) | 1.000 [0.84, 1.00] ¹ | UNMEASURED (no model confidence) |
| `ampersand-tutor-v0.1` | 20/20 | 0.950 [0.76, 0.99] | UNMEASURED (no model confidence) | 1.000 [0.84, 1.00] ¹ | UNMEASURED (no model confidence) |
| `osim-8b` | — | UNMEASURED | UNMEASURED | UNMEASURED | UNMEASURED |
| `mimesis-4b` | — | UNMEASURED | UNMEASURED | UNMEASURED | UNMEASURED |
| `mimesis-9b` | — | UNMEASURED | UNMEASURED | UNMEASURED | UNMEASURED |
| `userlm-8b` | — | UNMEASURED | UNMEASURED | UNMEASURED | UNMEASURED |
| `halo-gemma-2b` | — | UNMEASURED | UNMEASURED | UNMEASURED | UNMEASURED |

¹ Graded at the old 220-character cap. From the next run the gate also fails sends over the prompted 180 characters.

## How to read it

- **Two Ampersand models are not separable yet.** Both got 19/20 right, and the 95% intervals overlap fully. With n=20, an interval this wide is expected; a difference needs a few hundred cases to show.
- **Majority baseline:** the suite is balanced, so always answering `pass` (or always `send`) scores 0.50. Both models are well above it.
- **Send Prob MAE and Dispersion are not reported** for these models. The Ampersand session reply gives an action only, and the parser fills `prob_send` with a fixed prior (0.05 for `pass`, 0.90 for `send`), so those two numbers only restated accuracy. The run log printed 0.0735 / 0.0785 MAE and 0.423 dispersion; they are left out on purpose.
- **OSS models:** the Hugging Face Inference Router answered `model_not_supported` for all five, so they stay `UNMEASURED` until they run on a GPU (Colab or another host).

## Method

- Same 20 cases for every model; a row lists measured/attempted cases, and partial rows are not compared head to head.
- Proportions use the Wilson score interval, not a normal (CLT) interval, because n is small ([ICML 2025 position: Don't use the CLT in LLM evals with fewer than a few hundred datapoints](https://icml.cc/virtual/2025/poster/40132)).
- A trivial baseline is listed next to the scores, as SimBench does with its uniform baseline ([SimBench, arXiv 2510.17516](https://arxiv.org/html/2510.17516v1)).

## History

| Date (UTC) | Run | Suite | ampersand-v0.1 action acc | ampersand-tutor-v0.1 action acc |
| :--- | :--- | :--- | :---: | :---: |
| 2026-12-11 00:42 | [48683930335](https://github.com/Daisuke134/anicca/actions/runs/48683930335) | smoke (n=3) | 3/3 [0.44, 1.00] | not run |
| 2026-12-11 01:44 | [48692284963](https://github.com/Daisuke134/anicca/actions/runs/48692284963) | full, partial (HTTP 429) | 12/14 measured | 10/10 measured |
| 2026-12-11 01:52 | [48692773557](https://github.com/Daisuke134/anicca/actions/runs/48692773557) | full (n=20) | 19/20 [0.76, 0.99] | 19/20 [0.76, 0.99] |

## Next

- Grow the suite toward a few hundred cases so model differences can show.
- Run the five OSS simulators on a GPU host and fill their rows.
- Ask the model for a send probability (or sample several times) so MAE and dispersion become real measurements.
