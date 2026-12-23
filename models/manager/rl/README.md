# 介入するか、待つかの開発評価

[介入評価の仕様](../../../docs/superpowers/specs/2026-12-10-stimulus-arena-and-rl-gym.md)
にある6言語の合成対照課題を、[Prime Intellect Verifiers v0.5.2](https://github.com/PrimeIntellect-ai/verifiers/blob/v0.5.2/docs/building-environments.md)
でも実行する。公式の `Taskset` と `Task.score` を使い、採点は
[`compare_blind_policies`](blind_policy_eval.py) に任せる。既存の多ターン評価はそのまま残す。

`InterventionTaskset` は `contrast_scenarios()` の各発話を独立した1問として返す。
モデルに渡すのは共通の出力指示と `PolicyTurn` の言語、面、発話、休止時間だけ。
正解、シナリオ名、順番、判断理由は渡さない。採点側で入力と課題を照合する。
応答は Manager の選択結果から `choice` と `reply` だけを取り出したJSON 1件。
`listen`、`encourage`、`comic` は本文を伴う発話、`pass` と空文字は明示した沈黙を表す。
応答欠落、不正な組合せ、別課題の記録は採点を失敗させ、成功した沈黙に数えない。

隔離した Python 3.13 で `verifiers==0.5.2` を使う。リポジトリ直下で次の検証を実行する。

```sh
uv run --no-project --python 3.13 --with verifiers==0.5.2 python -m unittest models.manager.rl.tests.test_prime_intervention
```

同じ発話に対する応答と沈黙の両方で、Verifiers の報酬が既存のシミュレーションの候補側の値と一致することを確かめる。
これは応答判断を比較する開発試験。本人の便益、説法の正確さ、笑い、モデルの優劣は未測定。
実会話、研究用台帳、封印評価、外部サービスへの送信、重み更新、本番反映はこの経路の対象外。
