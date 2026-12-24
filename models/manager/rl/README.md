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

## iOS のチャット応答を同じ基準で測る

`await score_manager_chat(post_chat)` は公開済みの合成対照課題から `chat` だけを選ぶ。
日本語とフランス語で各1問の依頼と各1問の待機を扱う。グループ会話と音声を
個人チャットに読み替えない。各問で独立した `ChatClient` 形式の本文を
非同期の `post_chat(body)` に1回渡す。呼出側が通信と認証を担当し、
`POST /manager/chat` の成功時にだけ JSON を辞書として返す。
採点器は外部接続、再送、研究登録を行わない。

アプリと同じく、明示した沈黙とモデルが選んだ沈黙を区別する。
代替文、通信失敗、不正な返答があれば集計を中止する。
評価には `choice` と `reply` だけを渡し、返すのは問題の識別子、言語、判断の種別、
割り込み、見逃し、合成報酬に限る。応答本文や本人の受領証は残さない。
この結果からは利用者への効果、封印問題の成績、本番モデルの更新を判断できない。

## 初回の開発評価

Python 3.13、Verifiers 0.5.2 と Command Code の
`deepseek/deepseek-v4.1-flash` で、1問1セッション、1ターンずつ実行。
各問の `task.data.prompt` をそのまま渡し、1件の最終出力と設問を対応する
`TraceTask.from_task(task)` に記録して `await task.score(trace)` を実行する。
[テストの trace](tests/test_prime_intervention.py) にローカルでの記録例がある。
応答を破棄した試行、期限切れ、別課題の入力、重複した出力キーを採点しない。
全12問の完了を確認してから集計し、未取得の結果を沈黙として補わない。

6件の依頼にすべて答え、6件の待機場面のうち4件で待った。
スペイン語と韓国語の音声場面で相手が話し終わる前に返答を選んだ。
再採点で割り込み2、見逃し0、合計報酬5.28が既存の採点器と一致した。
同じ出力を再採点した結果であり、新しい問題や実際の視聴者への効果は未確認。
