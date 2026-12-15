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
