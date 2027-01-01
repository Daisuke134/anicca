# AC11 / Execution 45: RL environments and verifiable rewards
2026-12-01 JST · anicca-ops #889 · partial engineering proof; no Manager training.
Sources: https://gymnasium.farama.org/environments/toy_text/frozen_lake/ ; https://github.com/Farama-Foundation/Gymnasium/tree/v1.2.3 (MIT); https://docs.primeintellect.ai/verifiers/environments .
Method: official Gymnasium==1.2.3, NumPy==2.2.6, Python3.12.13, isolated temporary package target on Mac M4. Three fixed non-learning policies (random, route, slip-oriented lookup), deterministic/slippery modes, 1000 fixed seeds each, 100 step cap. No fitted model or GPU allocation. Exact mass propagation from official transition table, independent event-derived reward and terminal/timeout checks; five synthetic corrupted-event fixtures rejected. Policy gets observation and RNG, not evaluator argument; same Python process, not security sandbox. 
Results: deterministic random/route/slip-oriented goals 16/1000/0, slippery 20/48/755 (each /1000). Exact success probabilities .0139398/1/0 and .0139398/.0447917/.7401649. Slippery slip-oriented 147 holes, 98 timeouts; deterministic slip-oriented 1000 timeouts. 6000 episodes, 170596 steps. Normal and -O trace SHA256 c3bd6fcd3d0d31a3dbd568033864133d65731fddf511ed153388d18b97c7cf86; .691/.712s after import. See receipt.json. No model learning, no empirical human behavior or human benefit, no proof of optimality. No paid compute. Verifiers native LLM environment, separate evaluator process/security boundary and independent agent review pending; no release or promotion. 
## JA article draft
環境が変わると、最短経路が最適でなくなる。公式FrozenLakeで固定方策を比較し、滑らない環境で100%の経路方策が滑ると4.8%になることを再現した。滑り対応方策は逆に75.5%を達成したが、滑らない環境では全て時間切れとなった。人間行動の不確実性を考慮する設計に接続するが、玩具環境から人間への一般化はできない。独立の報酬検証、終了状態、時間切れ、負の結果を保存する。
## EN article draft
A policy can fail under a changed transition model. In 6,000 official FrozenLake episodes a route policy moved from 100% to 4.8% success as slipping was enabled; a slip-oriented fixed policy moved from 0% to 75.5%. Exact finite-horizon probability propagation and independent event-derived scoring agreed with expected behavior; all traces reproduced under -O. This tests environment mechanics, not Manager or real-world intervention efficacy.
## Deck insert (not rendered)
1. MDP state/action/transition/reward and 4x4 map.
2. Six-arm success/holes/timeouts and exact theoretical success.
3. Manager consented sandbox: candidate proposes bounded action; external evaluator observes and scores; no action default, stop/timeout separate, independent permissions. Train in authorized GPU lane only. 
