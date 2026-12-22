# 公開サイトの巻き戻りを防ぐ

2026-12-15 11:30:34 JST に [anicca-products](https://github.com/Daisuke134/anicca-products/actions/runs/49446327240) が新版を公開した。11:38:58 に [モノレポ](https://github.com/Daisuke134/anicca/actions/runs/49447521698) が記事を追加した際、サイト全体を別の版で公開した。両者の concurrency はリポジトリをまたがない。日本語・英語のトップに廃止した質問票が戻った。

## 現在の公開責任

- 復旧版は [anicca-products #1130](https://github.com/Daisuke134/anicca-products/pull/1130)。本番に送るのは同リポジトリの main の netlify-deploy.yml に限定する。記事・図・ダッシュボード更新も必ず同じ公開元に含める。
- モノレポの products-netlify-deploy.yml は緊急停止した。復帰させる場合にも、明示的なオーナー設定なしでは本番配備しない。記事と指標をこちらだけに追加しても本番公開にはならない。
- 移管時は両リポジトリの記事・図・各 overlay の差分を照合し、旧所有者の push・schedule・dispatch と実行中のジョブが停止したことを確認する。プレビューで全ルートと計測値を検証し、新所有者のリポジトリ変数 ANICCA_LANDING_OWNER に Daisuke134/anicca を設定してから有効にする。両方を同時に有効にしない。

## 受け入れ条件

1. 記事しか変わらない場合も公開候補の index、en、ja と日英 ManagerBench を検査する。古い質問票や比較セクションの欠落は公開前にエラーとする。
2. リリース後はカスタムドメインで manager-release.json の revision、トップ3経路、日英比較表、追加記事、図の内容を確認する。成功したジョブ数だけでは公開を判定できない。
3. ロールバック時は上の検査を満たす版を選ぶ。直前の配備が別の公開元の可能性がある。

回帰テストは node --test apps/landing/marketing/scripts/check-home-release.test.mjs で実行する。

## ManagerBenchの有償比較

日英の `/managerbench` と `/managerbench/ja` の比較相談欄は、`apps/landing/marketing/scripts/render-bench.py` から生成する。表示する会社メールとメール作成リンクの宛先を `anicca-agent@inkboxmail.com` にそろえ、同じ欄に有料サービス一覧 `/enterprise#simulation-diagnostic` を置く。既存の言語別件名、判断・対象集団・比較基準・希望時期の4項目、個人情報や機密情報を送らない注意書き、料金の個別相談を維持する。

生成後は `node --test apps/landing/marketing/tests/benchmark-export.test.mjs` で両言語を検査し、公開用マニフェストの対応するハッシュを更新する。公開時は一覧のリンク先に対象セクションが存在することも確認する。

GitHub の日英 README から、2案比較と任意の介入試験の診断へ進める。日英の ManagerBench 冒頭では、TactBench の試用リンクの隣に「有償比較の見積もり」（英語は「Get a comparison quote」）を置き、同じページの `#compare` に移動する。相談欄の有料サービス一覧から診断へ進める。評価とイベント設計は各言語の ManagerBench #compare から相談できる。決済や外部マーケットへの誘導は含めない。参照は [Langfuse](https://github.com/langfuse/langfuse) の冒頭にある商用入口と [DeepEval](https://github.com/confident-ai/deepeval) の流入元タグ。公開ページの識別子だけを utm_content に入れる。流入と見積もり合意、入金は別々に数える。両社の購入転換率は未確認。
